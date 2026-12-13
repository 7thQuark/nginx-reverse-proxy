# Nginx reverse proxy in front of Flask

[← Back to all guides: It Works On My Container](https://github.com/7thQuark/it-works-on-my-container)

Build a tiny Flask app and put Nginx in front of it. You talk to Nginx on port 8080; Nginx forwards requests to Flask, which is not reachable from outside. Docker runs both, so you only need Docker installed.

**You'll end up with:**

```
nginx-reverse-proxy/
├── app/
│   ├── app.py             # the Flask app
│   ├── requirements.txt   # Python packages
│   └── Dockerfile         # how to build the app image
├── nginx/
│   └── nginx.conf         # the proxy rules
├── docker-compose.yml     # runs Nginx + the app together
└── .gitignore
```

## 1. Make the project folder

```bash
mkdir nginx-reverse-proxy && cd nginx-reverse-proxy
mkdir app nginx
```

## 2. Python packages

Flask is the web framework; gunicorn is a production-grade server to run it.

Copy into **`app/requirements.txt`**:

```
flask
gunicorn
```

## 3. The app

Two routes. `/info` echoes the headers Nginx forwarded, so you can see them from Flask's side.

Copy into **`app/app.py`**:

```python
from flask import Flask, jsonify, request

app = Flask(__name__)


@app.route("/")
def home():
    return "Hello from Flask, served through Nginx."


@app.route("/info")
def info():
    # Shows what Flask sees: the headers Nginx forwarded.
    return jsonify(
        client_ip=request.headers.get("X-Real-IP"),
        forwarded_for=request.headers.get("X-Forwarded-For"),
        forwarded_proto=request.headers.get("X-Forwarded-Proto"),
        host=request.headers.get("Host"),
    )
```

| Route | Does |
|---|---|
| `GET /` | Greeting |
| `GET /info` | Shows `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto` and `Host` as Flask received them |

## 4. The Dockerfile

Builds an image with Python, your packages and your code.

Copy into **`app/Dockerfile`**:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
EXPOSE 5000
CMD ["gunicorn", "-b", "0.0.0.0:5000", "app:app"]
```

## 5. The Nginx config

`proxy_pass` sends every request to the `app` container (Compose makes that name resolve). The `proxy_set_header` lines pass the original host, client IP and scheme on to Flask. `add_header` stamps a header on every response so you can prove it came via Nginx.

Copy into **`nginx/nginx.conf`**:

```nginx
server {
    listen 80;

    location / {
        proxy_pass http://app:5000;

        # Pass the original request details on to Flask.
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Proof for the "Try it" step: only Nginx adds this header.
        add_header X-Served-By nginx always;
    }
}
```

## 6. Docker Compose

Runs two containers: `app` (Flask) and `nginx`. Only Nginx publishes a port (**8080**); `app` has no `ports:` so it is private to the Compose network.

Copy into **`docker-compose.yml`**:

```yaml
services:
  app:
    build: ./app
    # No "ports:" here. Only Nginx can reach this container.

  nginx:
    image: nginx:1.27
    ports:
      - "8080:80"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      - app
```

Keep build junk out of git. Copy into **`.gitignore`**:

```
__pycache__/
```

## 7. Run it

```bash
docker compose up --build
```

Wait for the `nginx` container to log that it is ready, then open <http://localhost:8080>.

## 8. Try it

```bash
# response headers: look for "Server: nginx" and "X-Served-By: nginx"
curl -i localhost:8080/

# what Flask saw: the forwarded headers
curl localhost:8080/info

# only nginx has a host port (0.0.0.0:8080->80); app shows just 5000/tcp
docker compose ps
```

## Stop and clean up

| Command | Does |
|---|---|
| `Ctrl+C` | Stop |
| `docker compose down` | Remove containers |
