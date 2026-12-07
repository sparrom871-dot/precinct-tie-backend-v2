FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt pyproject.toml setup.cfg ./
COPY src ./src
RUN python -m pip install --no-cache-dir -r requirements.txt && python -m pip install --no-cache-dir .
ENTRYPOINT ["precinct-ties"]
