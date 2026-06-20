#!/usr/bin/env python3
"""Focus Timer — Pomodoro-style productivity timer with session logging."""

import time
import os
import sys
import json
from datetime import datetime

LOG_FILE = os.path.join(os.path.dirname(__file__), "sessions.json")

COLORS = {
    "red":    "\033[91m",
    "green":  "\033[92m",
    "yellow": "\033[93m",
    "blue":   "\033[94m",
    "cyan":   "\033[96m",
    "bold":   "\033[1m",
    "reset":  "\033[0m",
}

def c(color, text):
    return f"{COLORS[color]}{text}{COLORS['reset']}"

def beep(times=1):
    for _ in range(times):
        sys.stdout.write("\a")
        sys.stdout.flush()
        time.sleep(0.2)

def clear_line():
    sys.stdout.write("\r\033[K")
    sys.stdout.flush()

def draw_bar(elapsed, total, width=40):
    filled = int(width * elapsed / total)
    bar = "█" * filled + "░" * (width - filled)
    pct = int(100 * elapsed / total)
    return f"[{bar}] {pct:3d}%"

def format_time(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"

def run_timer(label, minutes, color):
    total = minutes * 60
    start = time.time()

    print(f"\n  {c(color, c('bold', label))} — {minutes} min\n")

    try:
        while True:
            elapsed = time.time() - start
            if elapsed >= total:
                break
            remaining = total - elapsed
            bar = draw_bar(elapsed, total, width=38)
            line = f"  {bar}  {c(color, format_time(remaining))} restando"
            sys.stdout.write(f"\r{line}")
            sys.stdout.flush()
            time.sleep(0.5)
    except KeyboardInterrupt:
        clear_line()
        print(f"\n  {c('yellow', '⚠  Timer interrompido.')}")
        return False

    clear_line()
    print(f"  {c(color, draw_bar(total, total, width=38))}  {c(color, '00:00')} restando")
    beep(2 if "foco" in label.lower() else 1)
    print(f"\n  {c('green', c('bold', '✓ Concluído!'))}\n")
    return True

def load_log():
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE) as f:
            return json.load(f)
    return []

def save_session(label, minutes, completed):
    log = load_log()
    log.append({
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "label": label,
        "minutes": minutes,
        "completed": completed,
    })
    with open(LOG_FILE, "w") as f:
        json.dump(log, f, indent=2, ensure_ascii=False)

def show_history():
    log = load_log()
    if not log:
        print(f"\n  {c('yellow', 'Nenhuma sessão registrada ainda.')}\n")
        return

    total_focus = sum(s["minutes"] for s in log if "foco" in s["label"].lower() and s["completed"])
    sessions = len([s for s in log if "foco" in s["label"].lower() and s["completed"]])

    print(f"\n  {c('bold', 'Histórico de sessões')}\n")
    for s in log[-10:]:
        status = c("green", "✓") if s["completed"] else c("red", "✗")
        print(f"  {status}  {s['date']}  {s['label']:20s}  {s['minutes']} min")

    print(f"\n  {c('cyan', f'Total de foco: {total_focus} min em {sessions} sessões completadas')}\n")

def get_int(prompt, default):
    val = input(prompt).strip()
    if val == "":
        return default
    try:
        return max(1, int(val))
    except ValueError:
        return default

def main():
    print(f"\n  {c('bold', c('cyan', '🍅 Focus Timer'))}")
    print(f"  {c('cyan', '─' * 42)}\n")
    print(f"  {c('yellow', '[1]')} Iniciar sessão Pomodoro")
    print(f"  {c('yellow', '[2]')} Timer personalizado")
    print(f"  {c('yellow', '[3]')} Ver histórico")
    print(f"  {c('yellow', '[q]')} Sair\n")

    choice = input("  Escolha: ").strip().lower()

    if choice == "q":
        print()
        return

    if choice == "3":
        show_history()
        return

    if choice == "1":
        rounds = get_int(f"\n  Quantos pomodoros? [{c('cyan','4')}]: ", 4)
        focus_min = 25
        short_min = 5
        long_min  = 15

        for i in range(1, rounds + 1):
            print(f"\n  {c('bold', f'Pomodoro {i}/{rounds}')}")
            done = run_timer("🎯 Foco", focus_min, "red")
            save_session("🎯 Foco", focus_min, done)
            if not done:
                break

            if i < rounds:
                if i % 4 == 0:
                    input(f"  Pressione Enter para iniciar a {c('blue','pausa longa')} ({long_min} min)... ")
                    done = run_timer("☕ Pausa longa", long_min, "blue")
                    save_session("☕ Pausa longa", long_min, done)
                else:
                    input(f"  Pressione Enter para iniciar a {c('green','pausa curta')} ({short_min} min)... ")
                    done = run_timer("🌿 Pausa curta", short_min, "green")
                    save_session("🌿 Pausa curta", short_min, done)
                if not done:
                    break

        print(f"  {c('cyan', c('bold', f'Sessão concluída! {rounds} pomodoro(s) completo(s).'))}\n")

    elif choice == "2":
        label = input("\n  Nome da tarefa: ").strip() or "Tarefa"
        minutes = get_int(f"  Duração em minutos [{c('cyan','25')}]: ", 25)
        done = run_timer(f"⏱  {label}", minutes, "yellow")
        save_session(f"⏱  {label}", minutes, done)

    else:
        print(f"\n  {c('red', 'Opção inválida.')}\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n  {c('yellow', 'Até logo!')}\n")
