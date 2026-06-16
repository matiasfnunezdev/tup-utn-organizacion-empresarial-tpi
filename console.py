"""Adaptador de CONSOLA — corre el mismo `engine` que el webhook de WhatsApp.

Sirve para desarrollar y para la DEMO del coloquio sin depender de WhatsApp online.

Uso:
    python console.py                # usa el vendedor de prueba +5491100000001
    python console.py +5491100000002 # probar otro teléfono (suspendido, soporte, etc.)
"""
import logging
import sys

from app import engine


def main():
    logging.basicConfig(level=logging.INFO, format="  · %(name)s: %(message)s")
    phone = sys.argv[1] if len(sys.argv) > 1 else "+5491100000001"

    print("=" * 60)
    print(" Bot Vera — simulador de consola (canal: WhatsApp)")
    print(f" Teléfono simulado: {phone}")
    print(" (escribí 'exit' para terminar, 'salir' para reiniciar el flujo)")
    print("=" * 60)

    session = engine.new_session(phone)
    # El primer mensaje dispara la identificación (como el primer WhatsApp entrante).
    for reply in engine.handle(session, "hola"):
        print("BOT >", reply)

    while True:
        try:
            text = input("TÚ  > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nChau!")
            break
        if text.lower() in {"exit", "quit"}:
            break
        for reply in engine.handle(session, text):
            print("BOT >", reply)


if __name__ == "__main__":
    main()
