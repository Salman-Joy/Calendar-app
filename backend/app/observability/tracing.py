from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor


def install_tracing(app) -> None:
    FastAPIInstrumentor.instrument_app(app)
