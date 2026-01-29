from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import router
from app.database import engine, Base

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Bank Income Prediction API",
    description="API для прогноза доходов клиентов и рекомендаций финансовых продуктов",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1", tags=["api"])

@app.get("/")
def read_root():
    return {
        "message": "Bank Income Prediction API работает!",
        "status": "running",
        "docs": "/docs",
        "database": "PostgreSQL"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)