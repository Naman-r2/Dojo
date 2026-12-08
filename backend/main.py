import os
import traceback
from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()  # before the routers import modules that read the environment

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402

from api import auth, challenges, groups, leaderboard, notifications, submission, testcases, webhooks  # noqa: E402
from search.connection import ES_HOST, es  # noqa: E402
from utils.init_indices import ensure_indices  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await ensure_indices()
    except Exception as e:
        print(f"[startup] Elasticsearch is not reachable at {ES_HOST}: {e}\n"
              "          Start it with `docker compose up -d` in backend/.")
    yield
    await es.close()


app = FastAPI(title="DevDojo Backend", lifespan=lifespan)

default_origins = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173"
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", default_origins).split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    print("Unhandled exception:", traceback.format_exc())
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


for module in (auth, groups, challenges, testcases, submission, leaderboard, notifications, webhooks):
    app.include_router(module.router)


@app.get("/")
def root():
    return {"message": "Welcome to the DevDojo backend!"}


@app.get("/health")
async def health():
    try:
        elasticsearch_ok = await es.ping()
    except Exception:
        elasticsearch_ok = False
    return {"status": "ok" if elasticsearch_ok else "degraded", "elasticsearch": elasticsearch_ok}
