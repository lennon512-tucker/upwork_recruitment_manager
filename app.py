"""Local, interactive Upwork MCP client. No automatic sends or credential storage."""
import asyncio
import json
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit, parse_qs

URL = 'https://mcp.upwork.com/mcp'

class MemoryStorage:
    def __init__(self):
        self.tokens = self.client = None
    async def get_tokens(self): return self.tokens
    async def set_tokens(self, tokens): self.tokens = tokens
    async def get_client_info(self): return self.client
    async def set_client_info(self, client_info): self.client = client_info

class Callback:
    def __init__(self):
        self.result = None
        owner = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                parsed = urlsplit(self.path)
                if parsed.path != '/callback':
                    self.send_error(404); return
                params = parse_qs(parsed.query)
                if not params.get('state') or not (params.get('code') or params.get('error')):
                    self.send_error(400); return
                owner.result = params
                self.send_response(200)
                self.send_header('Content-Type', 'text/plain; charset=utf-8')
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(b'Authorization response received. Return to the application.')
        self.server = HTTPServer(('127.0.0.1', 0), Handler)
        self.server.timeout = 1
        self.uri = f'http://127.0.0.1:{self.server.server_port}/callback'
    async def redirect(self, url):
        if urlsplit(url).scheme != 'https':
            raise RuntimeError('Refusing non-HTTPS authorization URL.')
        print('Opening authorization in your browser. Sign in on Upwork only.')
        if not webbrowser.open(url):
            print('Open this authorization URL locally:', url)
    def wait(self):
        deadline = time.monotonic() + 300
        while self.result is None and time.monotonic() < deadline:
            self.server.handle_request()
        if self.result is None: raise TimeoutError('Authorization timed out.')
        if 'error' in self.result: raise RuntimeError('Authorization declined or failed.')
        return self.result['code'][0], self.result['state'][0]
    async def callback(self): return await asyncio.to_thread(self.wait)
    def close(self): self.server.server_close()

def display(value):
    if hasattr(value, 'model_dump'): value = value.model_dump(mode='json', by_alias=True, exclude_none=True)
    print(json.dumps(value, indent=2, ensure_ascii=False))

def relevant(tool):
    name = tool.name.lower()
    return (any(word in name for word in ('message', 'invit', 'talent', 'freelancer', 'account', 'job', 'room', 'proposal'))
            or name in ('search_tools', 'get_tool_help', 'execute_tool', 'set_tool_mode'))

async def prompt(text): return await asyncio.to_thread(input, text)

async def get_tools(session):
    tools = []
    cursor = None
    while True:
        page = await session.list_tools(cursor=cursor) if cursor else await session.list_tools()
        tools.extend(page.tools)
        cursor = page.nextCursor
        if not cursor: return tools

async def menu(session):
    while True:
        tools = [t for t in await get_tools(session) if relevant(t)]
        print('\n--- Upwork Recruitment Manager ---')
        for i, t in enumerate(tools, 1): print(f'{i:3}. {t.name}')
        print('  0. Exit')
        choice = await prompt('Choose a tool: ')
        if choice.strip() == '0': return
        if not choice.isdigit() or not 1 <= int(choice) <= len(tools):
            print('Invalid selection.'); continue
        tool = tools[int(choice)-1]
        print('\nTool:', tool.name, '\n', tool.description or '')
        print('Live input schema:'); display(tool.inputSchema)
        print('Enter a JSON object on one line. For no arguments, use {}. Blank cancels.')
        raw = await prompt('Arguments: ')
        if not raw.strip(): continue
        try:
            args = json.loads(raw)
            if not isinstance(args, dict): raise ValueError('Expected JSON object')
            from jsonschema import validate
            validate(instance=args, schema=tool.inputSchema)
        except Exception as exc:
            print('Invalid arguments:', exc); continue
        print('\nReview exact request:'); display({'tool': tool.name, 'arguments': args})
        print('A write action can contact a real person. Verify account, recipient, message, and job. Do not send unsolicited bulk messages.')
        if await prompt('Type APPROVE to execute this single request (or Enter to cancel): ') != 'APPROVE':
            print('Cancelled.'); continue
        try:
            result = await session.call_tool(tool.name, arguments=args)
            print('\nServer response (review any draft or required confirmation):')
            display(result)
            if result.isError: print('Server reported an error. No automatic retry.')
        except Exception as exc:
            print('Request failed or outcome is uncertain:', exc)
            print('Check Upwork before attempting the same write again. No automatic retry.')

async def main():
    from mcp import ClientSession
    from mcp.client.auth import OAuthClientProvider
    from mcp.client.streamable_http import streamablehttp_client
    from mcp.shared.auth import OAuthClientMetadata
    from pydantic import AnyUrl
    callback = Callback()
    try:
        auth = OAuthClientProvider(server_url=URL,
            client_metadata=OAuthClientMetadata(client_name='Local Recruitment Manager',
                redirect_uris=[AnyUrl(callback.uri)], grant_types=['authorization_code','refresh_token'],
                response_types=['code'], token_endpoint_auth_method='none'),
            storage=MemoryStorage(), redirect_handler=callback.redirect, callback_handler=callback.callback)
        async with streamablehttp_client(URL, auth=auth) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                print('Connected. Start with account selection and tool help, if available.')
                await menu(session)
    finally: callback.close()

if __name__ == '__main__':
    try: asyncio.run(main())
    except KeyboardInterrupt: print('\nExited.')
    except Exception as exc: print('Connection or setup failed:', exc); raise SystemExit(1)
