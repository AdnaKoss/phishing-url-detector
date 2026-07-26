from pydantic import BaseModel, Field, field_validator


class PredictRequest(BaseModel):
    url: str = Field(..., min_length=4, max_length=2048, examples=["https://www.paypal.com/signin"])

    @field_validator("url")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("url must not be blank")
        return v


class FeatureContribution(BaseModel):
    feature: str
    value: int
    importance: float
    approximated: bool


class PredictResponse(BaseModel):
    url: str
    classification: str  # "phishing" | "legitimate"
    confidence: float  # probability of the predicted class, 0-1
    phishing_probability: float
    legitimate_probability: float
    top_features: list[FeatureContribution]
    notes: list[str] = []


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_trained_at: str | None = None
