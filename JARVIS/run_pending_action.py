from Backend.Actions import execute_pending_action, PENDING_ACTION_FILE
import json
import sys

def main():
    success, msg = execute_pending_action()
    # Write result for GUI
    result_path = r"Frontend/Files/ActionsResult.data"
    with open(result_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps({'success': success, 'message': msg}, ensure_ascii=False))
    # Optionally remove pending action to avoid re-running
    try:
        import os
        if os.path.exists(PENDING_ACTION_FILE):
            os.remove(PENDING_ACTION_FILE)
    except Exception:
        pass

    print(success, msg)

if __name__ == '__main__':
    main()
