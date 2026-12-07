# Local Upwork Recruitment Manager — prototype

An interactive terminal application for discovering and calling Upwork's official MCP tools. It does not collect usernames/passwords, automate a browser, store tokens on disk, or send messages in bulk. No AI API key is needed for this interface.

## Setup
Requires Python 3.11+ and internet access. Extract the ZIP and open a terminal in the extracted folder.

Windows (PowerShell):
```
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```
macOS/Linux:
```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

## Usage
1. Sign in and authorize the connection in your normal browser. Enter your credentials only on Upwork's official sign-in page.
2. Select your account using the available account tools. If multiple accounts exist, verify client context.
3. Find the messaging, invitation, talent search or job tool in the live menu. If the server exposes a reduced tool set, use its search/help tools or switch to full tool mode if offered. The exact tool names and schemas are retrieved live.
4. Review the displayed schema and enter its required arguments as a single-line JSON object. No parameter names are guessed by the program.
5. Review the exact tool name, account, recipient and message. Type APPROVE to make one request. If the server returns a draft or asks for additional confirmation, review and follow the official confirmation procedure; this prototype does not automatically approve it.
6. Check the server response and your Upwork account before retrying any uncertain outcome. No automatic retries of failed tool calls are implemented.
7. Exit with 0. OAuth data is kept in process memory; sign-in may be necessary again on restart.

## Limitations
This is a CLI starter, not a finished graphical desktop product. It requires familiarity with JSON. Live OAuth, tool availability, callback registration, and real messaging have not been tested with an Upwork account. If OAuth rejects the dynamically selected loopback port or redirect URI, use a supported local MCP client from the official instructions rather than bypassing restrictions. The application uses the Python MCP SDK v1 interface and does not implement SDK v2. Upwork may require additional user confirmation or restrict messaging by account. No CSV import, persistent history, or automated follow-up is included. Do not share authorization URLs, cookies, credentials, or tokens. Respect Upwork limits and terms.

Official documentation: https://www.upwork.com/ai/mcp
SDK: https://github.com/modelcontextprotocol/python-sdk
