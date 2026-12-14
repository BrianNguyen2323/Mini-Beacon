# Decision to use uv over traditional pip and venv

- uv is a single tool that covers all the traditional setup of creating and managing the virtual environment, installs packages faster than pip, and has built in lockfile.
- downside is small eventhough it is a newer tool and may not be fully adopted by some legacy packages
- If something does break, I can export a requirements.txt and fall back to the traditional pip + venv methods since uv uses the standard pyproject.toml
