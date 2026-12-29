"""Binary files as JSON text (one base64 row per line). JSON is a type every host serves; bare 3D binaries are not always let through."""
import base64, json
ROW = 49152  # bytes per row, a multiple of 3 so that rows decode on their own
def pack(raw, path, kind, **extra):
    head = json.dumps(dict(type=kind, encoding='base64', bytes=len(raw), **extra), separators=(',', ':'))[:-1] + ',"data":[\n'
    rows = ',\n'.join('"' + base64.b64encode(raw[i:i + ROW]).decode() + '"' for i in range(0, len(raw), ROW))
    s = (head + rows + '\n]}\n').encode(); open(path, 'wb').write(s); return len(s)
