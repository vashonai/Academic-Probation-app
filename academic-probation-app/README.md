# Academic Probation App

Group project for Artificial Intelligence

Developed by:
- Xavier Kirlew (2111230)

## Requirements
- Python 3.12+
- [PostgreSQL](https://www.postgresql.org)
- [SWI Prolog](https://www.swi-prolog.org/download/devel)
- VS Code (recommended)
    - [Python extension](https://marketplace.visualstudio.com/items?itemName=ms-python.python)

## Running/Contributing Locally

### 1 - Clone the repo
Sign in with [Github Desktop](https://github.com/apps/desktop) and clone the repository to your device, or run the following command on the working directory you want to install it:
```
git clone https://github.com/AyoXavi/academic-probation-app.git
```

### 2 - Configure environment
You can configure the environment either in VS Code or in a CLI:

#### In VS Code:
Open the root of the project in VS Code and run the command "> Python: Create Environment". Then select an appropriate python binary to use as the interpreter:
![Create Environment](assets/vs-env.png)

#### In a CLI:
```
python -m pip venv .venv
```

### 3 - Activate environment

If using a Powershell terminal or cmd prompt, activate the environment by running this:
```
.venv\Scripts\Activate
```

### 4 - Install dependencies
Run the command in the terminal:
```
python -m pip install -r requirements.txt
```

### 5 - Create SQL Database
Once PostgreSQL is installed, you should have the "pgAdmin" IDE. Open it, connect to the database server and create a new database for this project if you don't have one already

### 6 - Environment variables
Copy `.env.example` into a file called `.env`. You must supply `DATABASE_URL` with the connection string for a PostgreSQL database you have running. See [Connection Strings Resource](https://www.postgresql.org/docs/current/libpq-connect.html#LIBPQ-CONNSTRING)

> <b>Note</b>: If using a connection url, it must be [percent encoded!](https://www.url-encode-decode.com)

### 7 - Run the app
Run the flask app:
```
flask run
```
or
```
python -m flask run
```

If the app starts successfully, everything should be ok and further development should be smooth