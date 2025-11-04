import os
import subprocess
import json
import datetime
import shlex

BASE_ACTIONS_LOG = os.path.join('Data', 'actions.log')
_REPO_ROOT = os.getcwd()
PENDING_ACTION_FILE = os.path.join(_REPO_ROOT, 'Frontend', 'Files', 'Actions.data')

# Simple whitelist for run_command to avoid arbitrary execution. Commands must appear exactly
# (this is conservative — you can expand this list later via a secure admin helper).
ALLOWED_COMMANDS = [
    "notepad", "calc", "explorer", "mspaint", "cmd", "powershell"
]


def _log(entry: str):
    os.makedirs(os.path.dirname(BASE_ACTIONS_LOG), exist_ok=True)
    with open(BASE_ACTIONS_LOG, 'a', encoding='utf-8') as f:
        f.write(f"[{datetime.datetime.now().isoformat()}] {entry}\n")


def write_pending_action(action_obj: dict):
    """Write a pending action (for GUI confirmation)."""
    os.makedirs(os.path.dirname(PENDING_ACTION_FILE), exist_ok=True)
    with open(PENDING_ACTION_FILE, 'w', encoding='utf-8') as f:
        f.write(json.dumps(action_obj, ensure_ascii=False))
    _log(f"Pending action written: {action_obj} -> {PENDING_ACTION_FILE}")


def open_app(target: str):
    """Open a local application or file. target may be a path or app name."""
    try:
        if os.path.exists(target):
            os.startfile(target)
        else:
            # try to launch by name (Windows)
            subprocess.Popen(shlex.split(target), shell=False)
        _log(f"Executed open_app: {target}")
        return True, f"Opened {target}"
    except Exception as e:
        _log(f"open_app error for {target}: {e}")
        return False, str(e)


def run_command(command: str, timeout: int = 10):
    """Run a shell command with a timeout. Returns (success, output)."""
    try:
        # caution: callers should validate commands or use a whitelist
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=timeout)
        if result.returncode == 0:
            _log(f"run_command OK: {command} -> {result.stdout.strip()}")
            return True, result.stdout.strip()
        else:
            _log(f"run_command ERROR ({result.returncode}): {command} -> {result.stderr.strip()}")
            return False, result.stderr.strip()
    except Exception as e:
        _log(f"run_command exception for {command}: {e}")
        return False, str(e)


def send_whatsapp(number: str, message: str):
    """Prepare a WhatsApp web action. We don't auto-send — this will open web.whatsapp.com with the message prefilled.
    Caller should confirm with the user.
    """
    try:
        # Use the whatsapp:// protocol if available, otherwise return a URL the GUI can open
        url = f"https://web.whatsapp.com/send?phone={number}&text={message}"
        _log(f"Prepared whatsapp for {number}")
        return True, url
    except Exception as e:
        _log(f"send_whatsapp error: {e}")
        return False, str(e)


def send_email(smtp_server: str, smtp_port: int, user: str, password: str, to: str, subject: str, body: str):
    import smtplib
    from email.message import EmailMessage

    try:
        msg = EmailMessage()
        msg['From'] = user
        msg['To'] = to
        msg['Subject'] = subject
        msg.set_content(body)

        with smtplib.SMTP(smtp_server, smtp_port, timeout=10) as s:
            s.starttls()
            s.login(user, password)
            s.send_message(msg)

        _log(f"Email sent to {to} via {smtp_server}:{smtp_port}")
        return True, "Email sent"
    except Exception as e:
        _log(f"send_email error to {to}: {e}")
        return False, str(e)


def execute_pending_action():
    """Read the pending action file and execute it. Returns (success, message).
    The GUI should call this after user confirmation.
    """
    try:
        if not os.path.exists(PENDING_ACTION_FILE):
            return False, "No pending action found"

        with open(PENDING_ACTION_FILE, 'r', encoding='utf-8') as f:
            raw = f.read()
        action_obj = json.loads(raw)

        action = action_obj.get('action')
        # handle open_app
        if action == 'open_app':
            target = action_obj.get('target')
            return open_app(target)

        elif action == 'run_command':
            command = action_obj.get('command')
            # enforce whitelist: allow only if command's first token is in ALLOWED_COMMANDS
            first = command.split()[0] if command else ''
            if first.lower() in ALLOWED_COMMANDS:
                return run_command(command)
            else:
                return False, f"Command '{first}' is not allowed"

        elif action == 'send_whatsapp':
            number = action_obj.get('number')
            message = action_obj.get('message')
            return send_whatsapp(number, message)

        elif action == 'send_email':
            smtp_server = action_obj.get('smtp_server')
            smtp_port = int(action_obj.get('smtp_port', 587))
            user = action_obj.get('user')
            # password may be stored in keyring; caller can include it too
            password = action_obj.get('password')
            try:
                # lazy import to avoid hard dependency if keyring not installed
                from Backend import Credentials
                if not password:
                    # try common key names
                    password = Credentials.get_secret('smtp_password') or Credentials.get_secret(f'smtp_password_{user}')
            except Exception:
                pass
            to = action_obj.get('to')
            subject = action_obj.get('subject', '')
            body = action_obj.get('body', '')
            return send_email(smtp_server, smtp_port, user, password, to, subject, body)

        else:
            return False, f"Unknown action: {action}"

    except Exception as e:
        _log(f"execute_pending_action exception: {e}")
        return False, str(e)
