# MT5 Smart Control Center

A phone-friendly dashboard for a Windows PC/VPS running MetaTrader 5. Android is the remote control; MT5 itself must run on Windows.

## Features
- Launch or stop the MT5 terminal process.
- View account balance, equity, and open positions.
- Pause/resume Expert Advisors that cooperate with the MT5SCC_PAUSED terminal global variable.
- Mobile-first browser dashboard with bearer-token authentication.

## Windows setup
1. Install MT5 and sign in manually to a demo account.
2. Install 64-bit Python 3.11.
3. Copy .env.example to .env and set a long random MT5_CONTROL_TOKEN and the terminal path.
4. In PowerShell run:
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python -m uvicorn app:app --host 127.0.0.1 --port 8765
5. Open http://127.0.0.1:8765 on Windows. For Android access, use Tailscale or WireGuard on both devices and bind only to a private VPN address.
6. Compile mql5/ControlBridge.mq5 in MetaEditor and attach it to a chart once.

## Important limitations and safety
- A Windows PC/VPS must remain on. GitHub and Android do not host/run MT5.
- The sample EA places no trades. It demonstrates the pause/resume switch only.
- Third-party EAs must explicitly support the MT5SCC_PAUSED global variable; this API cannot attach arbitrary EAs to charts.
- Stopping MT5 does not close broker-side positions.
- Never expose this API to the public internet or commit your .env file.
- Test on demo first. Automated trading can lose money.