"""
models.py — Estructuras de datos compartidas en todo el sistema.

Por qué usamos dataclasses:
- Son más simples que clases normales para guardar datos
- Generan automáticamente __init__, __repr__ y __eq__
- Sirven como documentación viva: cualquiera que lea esto sabe
  exactamente qué campos tiene cada objeto del sistema
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional
from enum import Enum


class ScrapeMode(Enum):
    """
    Los tres modos de operacion del sistema.
    Enum (enumeracion) significa que solo puede tener estos valores exactos.
    Esto evita errores como escribir "Smart" en lugar de "smart".
    """
    SMART = "smart"
    CRAWL = "crawl"
    AGENTIC = "agentic"


class JobStatus(Enum):
    """
    Estado posible de un job asincronico.
    Un job siempre empieza en QUEUED y termina en COMPLETED o FAILED.
    """
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ScrapeOptions:
    """
    Opciones opcionales que el usuario puede pasar en la request.
    field(default=...) define el valor por defecto si no se pasa el campo.
    """
    wait_for: str = "networkidle"      # Esperar a que la red este inactiva
    timeout_ms: int = 10000            # Timeout en milisegundos (10 segundos)
    take_screenshot: bool = False      # Capturar screenshot de la pagina


@dataclass
class ScrapeRequest:
    """
    Lo que el usuario envia en POST /scrape.
    Representa exactamente el JSON de entrada.
    """
    url: str
    instructions: str
    mode: ScrapeMode = ScrapeMode.SMART
    output_format: str = "json"
    options: ScrapeOptions = field(default_factory=ScrapeOptions)

    # max_pages solo aplica para modo CRAWL
    max_pages: Optional[int] = None
    follow_patterns: list[str] = field(default_factory=list)


@dataclass
class ScrapeMetadata:
    """
    Informacion sobre como fue el scrape: cuanto tardo, cuantos tokens uso.
    Esto es valioso para debugging y para facturar al usuario eventualmente.
    """
    url: str
    scraped_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    tokens_used: int = 0
    duration_ms: int = 0
    pages_scraped: int = 1


@dataclass
class ScrapeResult:
    """
    La respuesta completa que devuelve la API.
    'data' es Any porque puede ser cualquier JSON que el usuario pidio.
    """
    success: bool
    data: Any                                  # El JSON extraido por Claude
    metadata: ScrapeMetadata
    error: Optional[str] = None                # Solo se llena si success=False


@dataclass
class ScrapeJob:
    """
    Representa un job asincronico guardado en DynamoDB.
    Se crea cuando el modo es CRAWL o AGENTIC.
    """
    job_id: str
    status: JobStatus
    request: ScrapeRequest
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    result_url: Optional[str] = None           # Link a S3 cuando termina
    error: Optional[str] = None
    progress: dict = field(default_factory=dict)  # {"pages_scraped": 10, "total": 50}