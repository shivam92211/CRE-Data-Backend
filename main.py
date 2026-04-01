from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from routers import articles, lending, properties, insights, search, stats, upload

app = FastAPI(
    title="CRE Data Intelligence API",
    description="Commercial Real Estate Data Intelligence Pipeline API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


app.include_router(articles.router, prefix="/api", tags=["articles"])
app.include_router(lending.router, prefix="/api", tags=["lending"])
app.include_router(properties.router, prefix="/api", tags=["properties"])
app.include_router(insights.router, prefix="/api", tags=["insights"])
app.include_router(search.router, prefix="/api", tags=["search"])
app.include_router(stats.router, prefix="/api", tags=["stats"])
app.include_router(upload.router, prefix="/api", tags=["upload"])


@app.get("/")
def root():
    return {"status": "ok", "message": "CRE Data Intelligence API"}


@app.get("/health")
def health():
    return {"status": "healthy"}
