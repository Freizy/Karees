const { app, BrowserWindow, dialog } = require('electron');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const net = require('net');

let mainWindow = null;
let backend = null;

const isDev = !app.isPackaged;
// Project root = parent of electron/ in dev, Resources/backend in packaged build.
const PROJECT_ROOT = isDev ? path.join(__dirname, '..') : path.join(process.resourcesPath, 'backend');
// Embedded interpreter lives next to main.js in dev, Resources/python when packaged.
const PYTHON_ROOT = isDev ? path.join(__dirname, 'python') : path.join(process.resourcesPath, 'python');

function getPython() {
  if (process.platform === 'win32') {
    const bundled = path.join(PYTHON_ROOT, 'python.exe');
    if (fs.existsSync(bundled)) return bundled;
    return 'python';
  }
  const bundled = path.join(PYTHON_ROOT, 'bin', 'python3');
  if (fs.existsSync(bundled)) return bundled;
  return 'python3';
}

// Stable per-install SECRET_KEY stored in userData (settings default is insecure).
function getSecretKey() {
  const keyPath = path.join(app.getPath('userData'), 'secret_key');
  try {
    return fs.readFileSync(keyPath, 'utf8').trim();
  } catch {
    const key = require('crypto').randomBytes(48).toString('hex');
    fs.mkdirSync(path.dirname(keyPath), { recursive: true });
    fs.writeFileSync(keyPath, key);
    return key;
  }
}

// First-launch admin password: generated once, stored in userData so the
// operator can log in, then changed via the app.
function getInitialAdminPassword() {
  const pwPath = path.join(app.getPath('userData'), 'initial_admin_password.txt');
  try {
    return fs.readFileSync(pwPath, 'utf8').trim();
  } catch {
    const pw = require('crypto').randomBytes(9).toString('base64url');
    fs.mkdirSync(path.dirname(pwPath), { recursive: true });
    fs.writeFileSync(pwPath, pw + '\n');
    dialog.showMessageBoxSync({
      type: 'info',
      message: 'Initial admin login',
      detail:
        'Username: ' +
        (process.env.DESKTOP_ADMIN_USER || 'admin') +
        '\nPassword: ' +
        pw +
        '\n\nSaved to:\n' +
        pwPath +
        '\n\nChange this password after you log in.',
    });
    return pw;
  }
}

function getFreePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.listen(0, '127.0.0.1', () => {
      const port = srv.address().port;
      srv.close(() => resolve(port));
    });
    srv.on('error', reject);
  });
}

function waitForHealth(port, timeoutMs = 60000) {
  const start = Date.now();
  return new Promise((resolve, reject) => {
    const tryOnce = () => {
      const req = require('http').get(
        { host: '127.0.0.1', port, path: '/health/', timeout: 2000 },
        (res) => {
          let body = '';
          res.on('data', (c) => (body += c));
          res.on('end', () => {
            if (res.statusCode === 200 && body.includes('ok')) return resolve(true);
            retry();
          });
        }
      );
      req.on('error', retry);
      req.on('timeout', () => {
        req.destroy();
        retry();
      });
      function retry() {
        if (Date.now() - start > timeoutMs) return reject(new Error('Backend did not become healthy in time'));
        setTimeout(tryOnce, 1000);
      }
    };
    tryOnce();
  });
}

async function startBackend(port) {
  const userData = app.getPath('userData');
  const dbPath = path.join(userData, 'karees_desktop.db');
  const mediaPath = path.join(userData, 'media');
  fs.mkdirSync(mediaPath, { recursive: true });

  const env = {
    ...process.env,
    SECRET_KEY: getSecretKey(),
    DB_ENGINE: 'sqlite',
    SQLITE_NAME: dbPath,
    MEDIA_ROOT: mediaPath,
    DEBUG: 'False',
    ALLOWED_HOSTS: 'localhost,127.0.0.1',
    PYTHONUNBUFFERED: '1',
    KAREES_PROJECT_ROOT: PROJECT_ROOT,
    DESKTOP_ADMIN_USER: process.env.DESKTOP_ADMIN_USER || 'admin',
    DESKTOP_ADMIN_PASSWORD: getInitialAdminPassword(),
    DESKTOP_ADMIN_EMAIL: process.env.DESKTOP_ADMIN_EMAIL || '',
  };

  const python = getPython();
  const args = [path.join(PROJECT_ROOT, 'manage.py'), 'desktop_setup'];
  await new Promise((resolve, reject) => {
    const setup = spawn(python, args, { cwd: PROJECT_ROOT, env });
    setup.stdout.on('data', (d) => console.log('[setup]', d.toString()));
    setup.stderr.on('data', (d) => console.error('[setup]', d.toString()));
    setup.on('close', (code) => (code === 0 ? resolve() : reject(new Error('desktop_setup failed with code ' + code))));
    setup.on('error', reject);
  });

  backend = spawn(
    python,
    [path.join(PROJECT_ROOT, 'manage.py'), 'runserver', `127.0.0.1:${port}`, '--noreload'],
    { cwd: PROJECT_ROOT, env }
  );
  backend.stdout.on('data', (d) => console.log('[django]', d.toString()));
  backend.stderr.on('data', (d) => console.error('[django]', d.toString()));
  backend.on('exit', (code) => {
    console.error('Django backend exited with code', code);
    if (mainWindow && !mainWindow.isDestroyed()) {
      dialog.showErrorBox('Backend stopped', 'The local server stopped unexpectedly. The app will close.');
      app.quit();
    }
  });
}

function createWindow(port) {
  mainWindow = new BrowserWindow({
    width: 1366,
    height: 900,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
    },
  });
  mainWindow.loadURL(`http://127.0.0.1:${port}/`);
  mainWindow.once('ready-to-show', () => mainWindow.show());
  mainWindow.on('closed', () => (mainWindow = null));
}

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });

  app.whenReady().then(async () => {
    try {
      const port = await getFreePort();
      await startBackend(port);
      await waitForHealth(port);
      createWindow(port);
      try {
        const { autoUpdater } = require('electron-updater');
        autoUpdater.checkForUpdatesAndNotify().catch(() => {});
      } catch {
        // No update feed configured yet - skip silently.
      }
    } catch (err) {
      console.error(err);
      dialog.showErrorBox('Startup failed', String(err.message || err));
      app.quit();
    }
  });

  app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') app.quit();
  });

  app.on('before-quit', () => {
    if (backend) backend.kill();
  });
}
