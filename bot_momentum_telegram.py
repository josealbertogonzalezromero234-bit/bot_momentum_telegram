import logging
import pandas as pd
import numpy as np
from telegram.ext import Updater, MessageHandler, Filters
import re
import time

# ===== CONFIG =====
API_TOKEN = '8127711861:AAEAbo3UAMuyZ7RIqX1N3iXu1JjKvieaxwo'
CAPITAL_INICIAL = 80.0
RIESGO_POR_TRADE = 0.15  # 15%
LEV = 2  # apalancamiento simulado
# ==================

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")

capital_actual = CAPITAL_INICIAL
operaciones = []

# ===== Funciones base =====
def procesar_senal(texto):
    """
    Procesa mensajes tipo:
    LONG ETHUSDT 3450 SL 3400 TP 3500
    SHORT BTCUSDT 68200 SL 68500 TP 67000
    """
    try:
        patron = r"(LONG|SHORT)\s+([A-Z]+USDT)\s+(\d+(?:\.\d+)?)\s+SL\s+(\d+(?:\.\d+)?)\s+TP\s+(\d+(?:\.\d+)?)"
        match = re.match(patron, texto.strip().upper())
        if not match:
            return None

        side, symbol, entry, sl, tp = match.groups()
        entry, sl, tp = map(float, [entry, sl, tp])
        return {"side": side, "symbol": symbol, "entry": entry, "sl": sl, "tp": tp}
    except Exception as e:
        logging.error(f"Error procesando señal: {e}")
        return None

def simular_trade(senal):
    global capital_actual
    entry = senal["entry"]
    sl = senal["sl"]
    tp = senal["tp"]
    side = senal["side"]

    riesgo_usd = capital_actual * RIESGO_POR_TRADE
    qty = (riesgo_usd * LEV) / entry

    # Calcular resultado
    if side == "LONG":
        rr = (tp - entry) / (entry - sl)
        ganancia = riesgo_usd * rr if rr > 0 else -riesgo_usd
    else:  # SHORT
        rr = (entry - tp) / (sl - entry)
        ganancia = riesgo_usd * rr if rr > 0 else -riesgo_usd

    capital_actual += ganancia
    resultado = {
        "side": side,
        "symbol": senal["symbol"],
        "entry": entry,
        "sl": sl,
        "tp": tp,
        "rr": round(rr, 2),
        "ganancia": round(ganancia, 2),
        "capital": round(capital_actual, 2),
    }
    operaciones.append(resultado)
    return resultado

def handle_message(update, context):
    texto = update.message.text
    logging.info(f"Mensaje recibido: {texto}")
    senal = procesar_senal(texto)

    if not senal:
        update.message.reply_text("⚠️ Formato inválido. Usa: LONG/SHORT SYMBOL ENTRY SL STOP TP TAKEPROFIT")
        return

    resultado = simular_trade(senal)
    msg = (
        f"📊 Señal procesada:\n"
        f"{resultado['side']} {resultado['symbol']}\n"
        f"Entrada: {resultado['entry']} | SL: {resultado['sl']} | TP: {resultado['tp']}\n"
        f"R:R ≈ {resultado['rr']} | Ganancia: {resultado['ganancia']} USD\n"
        f"💰 Capital actual: {resultado['capital']} USD"
    )
    update.message.reply_text(msg)

def handle_error(update, context):
    logging.error(f"Error detectado: {context.error}")
    if update:
        update.message.reply_text("❌ Error interno, revisa la consola o el formato del mensaje.")

# ===== MAIN LOOP =====
def main():
    logging.info("Iniciando bot de momentum con Telegram...")
    updater = Updater(API_TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_message))
    dp.add_error_handler(handle_error)

    updater.start_polling()
    logging.info("Bot corriendo. Esperando señales...")
    updater.idle()

if __name__ == "__main__":
    main()
