const { app, BrowserWindow, ipcMain, dialog, Menu } = require("electron");
const path = require("node:path");
// const fs = require("node:fs/promises");
const { spawn } = require("child_process");

let pythonProcess = null;

const userDataPath = app.getPath("userData");

const settingsFilePath = path.join(userDataPath, "settings.json");
const dbFilePath = path.join(userDataPath, "data.db");
const hfCachePath = path.join(userDataPath, "hf_models");

function getPythonBackendPath() {
  const platform = process.platform === "win32" ? "windows" : "linux";
  const electronRoot = __dirname;
  const pythonBuildDir = path.join(
    electronRoot,
    "..",
    "lyrata-python-app",
    "build",
    platform,
    "backend_program"
  );
  let executablePath;
  if (platform === "windows") {
    executablePath = path.join(pythonBuildDir, "backend_program.exe");
  } else {
    executablePath = path.join(pythonBuildDir, "backend_program");
  }

  // Проверка существования пути (опционально, но полезно)
  // if (!fs.existsSync(executablePath)) {
  //     console.error(`Backend executable not found at: ${executablePath}`);
  //     return null;
  // }

  return executablePath;
}

function startPythonBackend() {
  const backendPath = getPythonBackendPath();
  if (!backendPath) {
    console.error("Cannot start Python backend: Path not found.");
    return;
  }
  const port = 5000;
  const args = [
    `--port`,
    port.toString(),
    `--settings-path`,
    settingsFilePath,
    `--db-path`,
    dbFilePath,
    `--hf-cache-path`,
    hfCachePath,
  ];
  console.log(`Starting Python backend: ${backendPath}`);
  console.log(`Arguments: ${args.join(" ")}`);

  const env = {
    ...process.env,
    PYTHONUNBUFFERED: "1",
  };

  pythonProcess = spawn(backendPath, args, {
    cwd: path.dirname(backendPath),
    env: env,
  });

  pythonProcess.stdout.on("data", (data) => {
    console.log(`Python stdout: ${data.toString()}`);
  });

  pythonProcess.stderr.on("data", (data) => {
    console.error(`Python stderr: ${data.toString()}`);
  });

  pythonProcess.on("close", (code) => {
    console.log(`Python process exited with code ${code}`);
    pythonProcess = null;
  });
}

const isDev = process.env.NODE_ENV === "development";

const createWindow = () => {
  // Создаём окно. sandbox по умолчанию true, но он мешает работе API
  const win = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: false,
    },
  });

  Menu.setApplicationMenu(null); // Полностью убирает полосу меню сверху

  filePath = path.join(__dirname, "build", "index.html");

  // Обработчик IPC для открытия файла
  ipcMain.handle("dialog:openFile", async (event) => {
    const { canceled, filePaths } = await dialog.showOpenDialog(win, {
      properties: ["openFile"],
      filters: [
        { name: "Text Files", extensions: ["txt", "html", "md"] },
        { name: "All Files", extensions: ["*"] },
      ],
    });

    if (canceled) {
      return null;
    } else {
      const filePath = filePaths[0];
      //   try {
      // const fileContent = await fs.readFile(filePath, { encoding: "utf8" });
      return filePath;
      //   } catch (error) {
      //     console.error("Failed to read file:", error);
      //     return null;
      //   }
    }
  });

  if (isDev) {
    win.loadURL("http://localhost:3000");
    win.webContents.openDevTools();
  } else {
    win.loadFile(path.join(__dirname, "build", "index.html"));
  }
};

// Останавливать приложение, когда все окна закрыты
app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

// Создание окна при готовности
app.whenReady().then(async () => {
  startPythonBackend();
  createWindow();

  // Для MacOS: если приложение запущено, но нет окон, при активации приложения будет открыто окно
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

function stopPythonBackend() {
  return new Promise((resolve) => {
    if (!pythonProcess) {
      console.log("Python backend is not running.");
      return resolve();
    }

    console.log("Stopping Python backend...");

    // 1. Устанавливаем слушатель для события 'close'
    // Как только процесс Python завершится, этот слушатель вызовет resolve()
    pythonProcess.on("close", (code) => {
      console.log(`Python process exited gracefully with code ${code}.`);
      pythonProcess = null;
      resolve();
    });

    // 2. Отправляем сигнал SIGINT (Ctrl+C)
    try {
      pythonProcess.kill("SIGINT");
    } catch (e) {
      console.warn(
        "Warning while sending SIGINT, process might be already closed:",
        e.message
      );
      resolve();
    }

    setTimeout(() => {
      if (pythonProcess) {
        console.error(
          "Python process did not close gracefully within 5 seconds. Forcing kill."
        );
        pythonProcess.kill("SIGKILL");
        pythonProcess = null;
        resolve();
      }
    }, 5000);
  });
}

app.on("window-all-closed", function () {
  if (process.platform !== "darwin") app.quit();
});

let quitting = false;
app.on("before-quit", async (event) => {
  event.preventDefault();
  if (quitting) app.quit();
  try {
    quitting = true;
    await stopPythonBackend();
  } catch (error) {
    console.error("Error during backend shutdown:", error);
  } finally {
    app.quit();
  }
});
