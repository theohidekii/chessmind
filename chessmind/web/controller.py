"""Application controller behind the web UI.

Wraps the Runner thread, keeps the shared state the UI renders, persists the user's settings and
fans events out to every connected browser (server-sent events).
"""
import json
import os
import queue
import subprocess
import sys
import threading
import time
from collections import deque

import chess

from ..analysis import analyze, chesscom, review, stats
from .. import config, installer, log, setup_check
from ..study import explain, puzzles
from ..bot import pwsource, strength
from ..bot.runner import DEFAULT_SETTINGS, PRESETS, Runner
from .chessapi import ApiError, PracticeEngine

L = log.get("web")
SETTINGS_PATH = config.ROOT / "settings.json"
BOOL_KEYS = ("show_arrows", "ponder", "humanize", "collect", "book", "adaptive", "autoplay", "next_game")
SAVED_KEYS = ("show_arrows", "ponder", "humanize", "collect", "book", "adaptive", "plies", "delay", "chesscom_user")
PRESET_NAMES = list(PRESETS)


def status_kind(text):
    if text.startswith(("Sua vez", "Jogando", "Jogou")):
        return "live"
    if text.startswith(("Falha", "Nenhum", "Chrome", "Leitura", "Lance", "Modo")):
        return "warn"
    return "wait"


class Controller:
    def __init__(self, settings_path=None, puzzle_bank=None):
        self.settings_path = settings_path or SETTINGS_PATH
        self._puzzles = puzzle_bank
        self.q = queue.Queue()
        self.settings = dict(DEFAULT_SETTINGS, chesscom_user="")
        self._cc_rows = {}
        self.preset, self.lines = PRESET_NAMES[0], 3
        self._load_settings()
        self.runner = None
        self.practice = PracticeEngine()
        self.logbook = deque(maxlen=150)
        self.last_alive = time.time()
        self._subs = []
        self._lock = threading.RLock()
        self.state = {
            "running": False, "status": {"text": "Parado", "kind": "idle"},
            "fen": chess.STARTING_FEN, "white_bottom": True, "sugg": [], "line": "", "line_tag": "",
            "last_move": None, "strength": None, "last_game": None,
            "busy": {"calibrating": False, "chrome": False, "installing": None, "importing": None},
        }
        self._closed = threading.Event()
        threading.Thread(target=self._pump, daemon=True, name="controller-pump").start()

    # ---------- puzzles ----------
    @property
    def puzzles(self):
        if self._puzzles is None:
            self._puzzles = puzzles.PuzzleBank()
        return self._puzzles

    def mistakes(self):
        """Your saved mistakes as puzzles (reloaded each time: new games add new ones)."""
        return puzzles.MistakeBank(engine=self.practice if self._engine_available() else None)

    @staticmethod
    def _engine_available():
        try:
            config.find_stockfish()
            return True
        except FileNotFoundError:
            return False

    # ---------- settings ----------
    def _load_settings(self):
        try:
            saved = json.loads(self.settings_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        for k in SAVED_KEYS:
            if k in saved:
                self.settings[k] = saved[k]
        if saved.get("preset") in PRESETS:
            self.preset = saved["preset"]
        if saved.get("lines") in (1, 2, 3):
            self.lines = saved["lines"]
        self.settings["autoplay"] = False          # safety: autopilot never starts switched on
        self.settings["next_game"] = False

    def _save_settings(self):
        data = {k: self.settings[k] for k in SAVED_KEYS}
        data.update(preset=self.preset, lines=self.lines)
        try:
            self.settings_path.write_text(json.dumps(data, indent=1), encoding="utf-8")
        except OSError as e:
            L.warning("nao consegui salvar as configuracoes: %s", e)

    def update_settings(self, patch):
        for key, value in patch.items():
            if key == "preset":
                if value not in PRESETS:
                    raise ApiError(400, "Preset desconhecido.")
                self.preset = value
            elif key == "lines":
                if value not in (1, 2, 3):
                    raise ApiError(400, "Escolha de 1 a 3 jogadas.")
                self.lines = value
            elif key in BOOL_KEYS:
                self.settings[key] = bool(value)
            elif key == "plies":
                self.settings[key] = max(2, min(12, int(value)))
            elif key == "chesscom_user":
                try:
                    self.settings[key] = chesscom.check_user(value) if value else ""
                except chesscom.ChessComError as e:
                    raise ApiError(400, str(e))
            elif key == "delay":
                self.settings[key] = max(0.3, min(8.0, float(value)))
            else:
                raise ApiError(400, f"Configuração desconhecida: {key}")
        self._save_settings()
        self.emit_state()

    # ---------- events to the browsers ----------
    def subscribe(self):
        sub = queue.Queue()
        with self._lock:
            self._subs.append(sub)
        sub.put(("state", self.snapshot()))
        return sub

    def unsubscribe(self, sub):
        with self._lock:
            if sub in self._subs:
                self._subs.remove(sub)

    def client_count(self):
        with self._lock:
            return len(self._subs)

    def publish(self, event, data):
        with self._lock:
            for sub in self._subs:
                sub.put((event, data))

    def toast(self, kind, text):
        self.publish("toast", {"kind": kind, "text": text})

    def emit_state(self):
        self.publish("state", self.snapshot())

    def snapshot(self):
        calibration = None
        if config.CONFIG_PATH.exists() and config.TEMPLATES_PATH.exists():
            try:
                calibration = {"white_bottom": config.load_calibration().get("white_bottom", True)}
            except (OSError, ValueError):
                calibration = None
        with self._lock:
            snap = dict(self.state)
            snap["settings"] = dict(self.settings, preset=self.preset, lines=self.lines)
            snap["presets"] = PRESET_NAMES
            snap["calibration"] = calibration
            snap["log"] = list(self.logbook)[-60:]
        return snap

    def _log(self, text):
        text = text.rstrip()
        if text:
            self.logbook.append(text)

    # ---------- runner messages ----------
    def _pump(self):
        while not self._closed.is_set():
            try:
                msg = self.q.get(timeout=0.5)
            except queue.Empty:
                msg = None
            try:
                if msg is not None:
                    self._handle(msg)
                self._watchdog()
            except Exception:
                L.exception("erro ao tratar mensagem do runner: %r", msg)

    def _watchdog(self):
        st = self.state
        if self.runner and time.time() - self.last_alive > 6 and st["sugg"]:
            st["sugg"] = []
            st["status"] = {"text": "Sem resposta do motor", "kind": "error"}
            self._log("Sem resposta há 6s: setas removidas.")
            self.emit_state()
            self.last_alive = time.time()

    def _handle(self, msg):
        kind, st = msg[0], self.state
        if kind == "alive":
            self.last_alive = time.time()
            return
        if kind == "status":
            st["status"] = {"text": msg[1], "kind": status_kind(msg[1])}
        elif kind == "board":
            st["fen"] = msg[1]
        elif kind == "sugg":
            st["fen"] = msg[1]
            st["sugg"] = [{"uci": u, "san": s, "ev": e} for u, s, e in msg[2]]
        elif kind == "clear":
            st["sugg"] = []
        elif kind == "line":
            text = msg[1]
            head, _, tail = text.partition("  (")
            st["line"], st["line_tag"] = head, tail.rstrip(")")
        elif kind == "orient":
            st["white_bottom"] = bool(msg[1])
        elif kind == "lastmove":
            _, number, san, label, loss, best, *rest = msg
            st["last_move"] = {"number": number, "san": san, "label": label, "loss": round(loss, 1),
                               "best": best, "uci": rest[0] if rest else None}
        elif kind == "strength":
            st["strength"] = {"elo": msg[1], "name": msg[2]}
        elif kind == "auto":
            self.settings["autoplay"] = bool(msg[1])
            if not msg[1]:
                self.toast("warn", "Jogar sozinho foi desligado.")
        elif kind == "log":
            self._log(msg[1])
        elif kind == "review":
            summary, path = msg[1], msg[2]
            st["last_game"] = {"id": os.path.splitext(os.path.basename(path))[0], "accuracy": summary.get("accuracy"),
                               "opening": summary.get("opening"), "outcome": summary.get("outcome")}
            acc = summary.get("accuracy")
            self.toast("ok", "Partida salva" + (f" · precisão {acc:.0f}%" if acc is not None else ""))
        elif kind == "error":
            st["status"] = {"text": "Erro: " + msg[1][:80], "kind": "error"}
            self._log("ERRO: " + msg[1])
            self.toast("error", msg[1])
        elif kind == "stopped":
            self.runner = None
            st["running"] = False
            st["sugg"] = []
            if st["status"]["kind"] != "error":
                st["status"] = {"text": "Parado", "kind": "idle"}
        self.emit_state()

    # ---------- commands ----------
    def start(self):
        if self.runner:
            raise ApiError(409, "O coach já está rodando.")
        checks = setup_check.run_checks()
        missing = [c.label for c in checks if c.required and not c.ok]
        if missing:
            raise ApiError(409, "Falta instalar: " + ", ".join(missing) + ".")
        if not (config.CONFIG_PATH.exists() and config.TEMPLATES_PATH.exists()):
            raise ApiError(409, "Calibre antes de iniciar: abra o Chrome, comece uma partida e clique em Calibrar.")
        self.last_alive = time.time()
        self.runner = Runner(self.q, self.preset, self.lines, self.settings)
        self.runner.start()
        self.state["running"] = True
        self.state["status"] = {"text": "Iniciando...", "kind": "wait"}
        self.emit_state()

    def stop(self):
        if self.runner:
            self.runner.stop()
            self.state["status"] = {"text": "Parando...", "kind": "wait"}
            self.emit_state()
            runner = self.runner
            # a runner stuck inside the browser/engine must not lock the UI forever
            threading.Timer(5.0, self._force_stop, args=(runner,)).start()

    def _force_stop(self, runner):
        if self.runner is runner:
            self._log("O motor não respondeu ao parar; liberando a interface.")
            self.q.put(("stopped",))

    def open_chrome(self):
        try:
            pwsource.launch_chrome()
        except FileNotFoundError as e:
            raise ApiError(409, str(e))
        self._log("Chrome do coach aberto.")

    def calibrate(self):
        if self.runner:
            raise ApiError(409, "Pare o coach antes de calibrar.")
        if self.state["busy"]["calibrating"]:
            raise ApiError(409, "A calibração já está em andamento.")
        self._set_busy("calibrating", True)

        def work():
            ok = False
            try:
                p = subprocess.Popen([config.console_python(), "calibrate_pw.py"], cwd=str(config.ROOT),
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                     creationflags=0x08000000 if sys.platform == "win32" else 0)
                for line in p.stdout:
                    self._log(line)
                p.wait()
                ok = p.returncode == 0
            except Exception as e:
                self._log(f"Falha ao calibrar: {e}")
            self._set_busy("calibrating", False)
            self.toast("ok" if ok else "error", "Calibração concluída." if ok else
                       "A calibração falhou. Veja o registro em Jogar.")

        threading.Thread(target=work, daemon=True, name="calibrate").start()

    def _set_busy(self, key, value):
        self.state["busy"][key] = value
        self.emit_state()

    def explain(self, prompt):
        ok, why = explain.available()
        if not ok and not explain.is_cached(prompt):
            raise ApiError(503, why)
        try:
            return explain.explain(prompt)
        except Exception as e:
            L.warning("explicacao falhou: %s", e)
            raise ApiError(502, f"Não foi possível obter a explicação: {type(e).__name__}: {e}")

    def install(self, fix):
        runners = {
            "stockfish": lambda prog: installer.download_stockfish(prog),
            "eco": lambda prog: installer.get_eco(prog),
            "syzygy": lambda prog: installer.get_syzygy(4, prog),
        }
        if fix not in runners:
            raise ApiError(400, "Item desconhecido.")
        if self.state["busy"]["installing"]:
            raise ApiError(409, "Já existe um download em andamento.")
        self._set_busy("installing", fix)

        def work():
            error = None
            try:
                runners[fix](lambda msg, frac=None: self.publish("setup", {"fix": fix, "msg": msg, "frac": frac}))
            except Exception as e:
                L.warning("instalacao falhou: %s", e)
                error = f"{type(e).__name__}: {e}"
            self._set_busy("installing", None)
            self.publish("setup", {"fix": fix, "done": True, "error": error})
            self.toast("error" if error else "ok", error or "Instalação concluída.")

        threading.Thread(target=work, daemon=True, name="install").start()

    # ---------- chess.com ----------
    def chesscom_sync(self, user=None):
        """Your latest finished games plus daily games in progress, straight from chess.com."""
        try:
            user = chesscom.check_user(user or self.settings.get("chesscom_user"))
            rows, daily = chesscom.recent(user), chesscom.in_progress(user)
        except chesscom.ChessComError as e:
            raise ApiError(502, str(e))
        if user != self.settings.get("chesscom_user"):
            self.settings["chesscom_user"] = user
            self._save_settings()
            self.emit_state()
        self._cc_rows = {r["id"]: r for r in rows}
        saved = {g.get("source", {}).get("id"): g["date"] for g in stats.load_games(review.GAMES_DIR)}
        games = [dict({k: v for k, v in r.items() if k != "pgn"}, saved=saved.get(r["id"])) for r in rows]
        return {"user": user, "games": games, "daily": daily}

    def chesscom_import(self, ids):
        """Analyses the chosen games with Stockfish in the background and adds them to Partidas."""
        rows = [self._cc_rows[i] for i in ids if i in self._cc_rows]
        if not rows:
            raise ApiError(400, "Busque as partidas do chess.com primeiro.")
        if not self._engine_available():
            raise ApiError(409, "Falta o Stockfish. Instale em Ajustes.")
        if self.state["busy"]["importing"]:
            raise ApiError(409, "Já existe uma análise em andamento.")
        self._set_busy("importing", {"game": 1, "of": len(rows), "frac": 0.0})

        def work():
            done, error = [], None
            try:
                engine = analyze.open_engine()
                try:
                    for n, row in enumerate(rows, 1):
                        def tick(i, total, n=n):
                            self.state["busy"]["importing"] = {"game": n, "of": len(rows), "frac": i / total}
                            self.emit_state()
                        done.append(analyze.import_game(row, engine, tick=tick))
                finally:
                    engine.quit()
            except Exception as e:
                L.warning("analise do chess.com falhou: %s", e)
                error = f"{type(e).__name__}: {e}"
            self._set_busy("importing", None)
            self.publish("imported", {"stamps": done, "error": error})
            self.toast("error" if error else "ok", error or f"{len(done)} partida(s) analisada(s) e salva(s).")

        threading.Thread(target=work, daemon=True, name="chesscom-import").start()

    def reset_strength(self):
        strength.StrengthManager().reset()
        self.state["strength"] = None
        self.emit_state()

    def strength_table(self):
        data = strength.StrengthManager().data
        return [{"name": k, **v} for k, v in sorted(data.items())]

    def open_folder(self, which):
        from ..analysis import review
        folders = {"games": review.GAMES_DIR, "logs": log.LOG_DIR}
        if which not in folders:
            raise ApiError(400, "Pasta desconhecida.")
        folders[which].mkdir(exist_ok=True)
        os.startfile(str(folders[which]))

    # ---------- shutdown ----------
    def close(self):
        self.settings["autoplay"] = False
        if self.runner:
            self.runner.stop()
            self.runner.join(timeout=4)
        self.practice.close()
        self._closed.set()
