# Inverter Simulator - InfluxDB 3.0 Project

This is a Python project that simulates reading a solar inverter and saves its data to InfluxDB 3.0. it employs a layered software architecture to ensure the system is easy to maintain and test.

---

## Construction History: How we initialized this InfluxDB project

For this project to work exactly as it does now, we had to go through an initial structured process focused on startup security:

1. **Base Installation:** InfluxDB 3 Core was installed on Windows (using a script executed in a local terminal). Upon completion of the installation, the server was born "virgin," starting on port 8181.
2. **Master Key (Token) Generation:** InfluxDB 3 does NOT include tokens or users by default. Therefore, we directly used the main binary (influxdb3.exe) located in the Windows folders to execute the `create token --admin` command. This was the only window of opportunity to generate the key, as InfluxDB 3 prevents creating or reading new administrators once its initial configuration is locked.
3. **Exclusive Database Creation:** Having that long credential it generated (starting with apiv3_...), it was used to inject another command: `influxdb3.exe create database inverter_db --token <OUR_NEWLY_CREATED_TOKEN>`. This allowed building the space (inverter_db) where our solar panel/inverter data would fall.
4. **Secure Backup:** Finally, we took that long key and created the hidden .env file by pasting it there under the `INFLUXDB_TOKEN` variable, ensuring that any Python file would take it from there silently without needing to reprogram the scripts.

---

## Project Architecture

We have implemented a layered architecture. The main components are:

- **Configuration (.env, config.py)**: Centralizes all environment variables so that the code does not expose passwords or tokens directly.
- **Domain (domain.py)**: Models the pure object and business rules of an Inverter (power, current, voltages, etc.) using pydantic.
- **Repository (repository.py)**: Isolates the code related to the database (InfluxDB 3.0). Maps the InverterMeasurement object to the InfluxDB Point format and handles sending it.
- **Services (simulator.py)**: Implements the application logic by simulating new information (randomized) every exact second.
- **Main Scripts (main.py, query_data.py)**: Entry points for the user. main.py starts the simulator, while query_data.py performs queries to the database in isolation.

## Part 1: Database Connection Explanation

For modern systems, InfluxDB evolved in its version 3 to a core called "InfluxDB 3 Core" that allows queries using SQL and optimized massive performance using Parquet/Arrow.
Our Python application uses the official `influxdb3-python` package.

### Data Writing Flow (repository.py)
1. Initialize the connection client by specifying the Host, Database (inverter_db), and an Admin Token.
2. Use the auxiliary constructor class `Point("measure")` from the package. Define the tags (metadata labels for equipment status) and fields (numerical data).
3. Insert the "Point" by calling `self.client.write(record=point)`.

### Intelligent Token Control
Thanks to the auth_manager.py file, this project is authentication-error-proof.
If you accidentally modify the .env or the database revokes the Token, Python will detect it. The system will catch the `Error 401 Unauthorized`, call the influxdb3.exe CLI transparently, autogenerate a new token, refresh your .env file, build the database if missing, and retry sending the data in the same fraction of a second without crashing the program!

However, remember that for security, InfluxDB prohibits autogenerating a token if an administrator already exists without presenting the original token. Therefore, if you need to generate or manage your tokens from the local console (CLI), use this format:

**From your terminal in the InfluxDB folder (influxdb3-core-x.x.x):**
```bash
# 1. Create the first master token (If the DB is 100% virgin and new)
influxdb3.exe create token --admin

# 2. Generate a SECOND backup token (Requires you to have the original token saved)
influxdb3.exe create token --admin --name "backup_token" --token "YOUR_ORIGINAL_TOKEN_HERE"

# 3. Create a new authorized database
influxdb3.exe create database inverter_db --token "YOUR_ORIGINAL_TOKEN_HERE"
```

### JSON Reading Flow (query_data.py)
Unlike previous versions based on InfluxQL, we use standard SQL syntax for universal compatibility:
```sql
SELECT * FROM "measure" ORDER BY time DESC LIMIT 5
```
The client responds with a highly efficient "Arrow Table" format that we finally convert into a traditional JSON dictionary array.

---

## Part 2: InfluxDB vs MongoDB

You might wonder, why and how does InfluxDB work differently from a more conventional database like MongoDB?

### What is and how does InfluxDB work?
InfluxDB is a Time-Series Database (TSDB); it was explicitly designed from scratch to handle time series (massive amounts of data and sensors stacked over time).

Unlike traditional relational databases, InfluxDB assumes that ALL data coming in will have a timestamp. Internally, it archives points (Points) in compressed storage engines where time acts as a "universal primary key."

### Quick comparison with MongoDB

| Feature | InfluxDB | MongoDB |
| :--- | :--- | :--- |
| **Main Architecture** | Optimized for Time-Series. | Optimized for Documents (Pages, long texts, nested JSON). |
| **Writing Performance** | Ultra-High. Can ingest millions of points per second thanks to memory buffers before passing them to compact disk. | High. But requires extensive indexing schemes when ingesting volume quickly. |
| **Structure** | A Point requires flat data: Tags (indexed metadata) and Fields (unindexed numbers). | A Document supports deeply nested JSON (arrays of arrays, complex objects). |
| **Retention (TTL)** | Has native cleanup (Data Retention). You can tell it "Automatically destroy data older than 30 days," eliminating the need for massive manual maintenance. | Massively deleting data (Garbage Collection) can be very slow and consume high CPU during peaks. |
| **Ideal Use Cases** | IoT, GPU/Server monitoring, Stock Markets, Photovoltaic equipment. | User Catalogs, Shopping systems, Comments/Social networks. |

In summary, MongoDB would save a complex state a user is working on (e.g., Your Facebook profile). InfluxDB, on the other hand, would monitor how many likes have been born every millisecond for the past 5 years on Facebook using much less disk space.

---

## Project Installation (On other Computers)

If you want to take this project to a different computer from where you originally programmed it (e.g., share it with a colleague or take it to a local server), you must follow this set of universal installation steps:

### 1. Clone and prepare Python
1. Copy this entire folder to the new PC. (Ensure the PC has Python 3 installed).
2. Open the terminal in the project folder and create a new virtual environment (Windows environments are not transferable if you copy the venv folder):
   ```bash
   # Optional but highly recommended:
   python -m venv venv
   ```
3. Activate the environment and install the necessary libraries with the Python package manager (Pip):
   ```bash
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
4. Open the .env file and configure the settings. Below is a detailed explanation of each variable:

| Variable | Description | Where to get it / How to configure it |
| :--- | :--- | :--- |
| `INFLUXDB_HOST` | The URL where your InfluxDB 3 server is running. | By default, it is `http://127.0.0.1:8181` for local installations. |
| `INFLUXDB_DATABASE` | The name of the database where the data will be stored. | You define this name (e.g., `inverter_db`). It must be created using the CLI `create database` command. |
| `INFLUXDB_TOKEN` | The unique authentication string (API Key) required to access the server. | Generate it using the command `influxdb3.exe create token --admin`. It usually starts with `apiv3_`. |
| `INFLUXDB_ORG` | The organization name used as a workspace container. | For InfluxDB 3 Core (local), this is a generic identifier (e.g., `my-org`). You can use any name. |
| `INFLUX_CLI_PATH` | The absolute local path to your `influxdb3.exe` binary. | Locate the folder where you downloaded/extracted InfluxDB 3 and copy the full path to the `.exe` file. |

### 2. Synchronize InfluxDB (Choose a route)
Depending on what you are going to do with the database on the new computer, you must configure the .env file:

- **Route A (Connect remotely to the original PC):**
  If you want the new computer to work as just another "Sensor" but save the data to the InfluxDB database on your first computer, simply edit the .env file on the new machine and change `INFLUXDB_HOST=http://127.0.0.1:8181` to the actual local IP of the main machine on your network (e.g., `http://192.168.1.15:8181`).

- **Route B (Install a new engine for local development):**
  If you prefer to have a parallel InfluxDB engine entirely from scratch on the new PC:
  1. Install InfluxDB v3 on that computer.
  2. Generate a new token by running `influxdb3.exe create token --admin` on that PC.
  3. Replace the old `INFLUXDB_TOKEN` with the newly generated token in your .env.
  4. Create your database by running `influxdb3.exe create database inverter_db --token <YOUR_TOKEN>`.

---

## Part 3: Project Execution (Day to Day)

Follow these steps to operate your project daily or after installing it.

### 1. Activate your Virtual Environment
To keep libraries isolated from your system.
**Command Prompt (CMD):**
```cmd
.\venv\Scripts\activate.bat
```
**PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```

### 2. Inject data into InfluxDB (Run Simulator)
Use this command to start the simulator in real-time.
```bash
python main.py
```
*(To stop it, use Ctrl+C)*

### 3. Query data in JSON (Read DB)
In another terminal run:
```bash
python query_data.py
```
