# usage: source airflow_env.sh   (from the repo root, venv active)
export AIRFLOW_HOME="$(pwd)/airflow_home"
export AIRFLOW__CORE__DAGS_FOLDER="$(pwd)"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
# macOS: без этого воркеры Airflow иногда падают с SIGSEGV (fork + Objective-C)
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
export NO_PROXY="*"
echo "AIRFLOW_HOME=$AIRFLOW_HOME"
export no_proxy="*"
export PYTHONFAULTHANDLER=1
export AIRFLOW__WEBSERVER__WORKERS=1export AIRFLOW__CORE__EXECUTE_TASKS_NEW_PYTHON_INTERPRETER=True
