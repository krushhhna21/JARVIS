from pathlib import Path
p = Path(r'E:/JARVIS/JARVIS/Frontend/Files/Actions.data')
try:
    p.write_text('{"test": true}', encoding='utf-8')
    print('write ok')
    p.unlink()
except Exception as e:
    print('write failed', e)
