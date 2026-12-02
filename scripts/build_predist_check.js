// Runs as `npm run predist` before electron-builder.
// Fails fast with a clear message if the installer would ship broken.
const fs = require('fs');
const path = require('path');

const root = path.join(__dirname, '..');
const fail = (msg) => {
  console.error('PRE-DIST CHECK FAILED: ' + msg);
  process.exit(1);
};

const pythonExe = path.join(root, 'electron', 'python', process.platform === 'win32' ? 'python.exe' : 'bin/python3');
if (!fs.existsSync(pythonExe)) {
  fail(
    'Embedded Python missing at electron/python/. ' +
    'Unpack the embeddable Python 3.14 zip there first (see electron/README.md).'
  );
}

const staticfiles = path.join(root, 'staticfiles');
try {
  const entries = fs.readdirSync(staticfiles);
  if (entries.length === 0) fail('staticfiles/ is empty. Run: python scripts/build_desktop.py');
} catch {
  fail('staticfiles/ not found. Run: python scripts/build_desktop.py');
}

console.log('Pre-dist checks OK.');
