const path = require("path");

module.exports = {
  apps: [{
    name: "power-demand-dashboard",
    cwd: __dirname,
    script: path.join(__dirname, ".venv/Scripts/pythonw.exe"),
    args: "-m streamlit run dashboard/app.py --server.port 4211 --server.address 127.0.0.1 " +
          "--server.headless true --browser.gatherUsageStats false",
    interpreter: "none",
    env: { PYTHONUNBUFFERED: "1", PYTHONIOENCODING: "utf-8" },   // DEMO_PIN unset locally = no gate
    autorestart: true,
    max_restarts: 10,
    restart_delay: 3000,
    max_memory_restart: "500M",
    time: true
  }]
};
