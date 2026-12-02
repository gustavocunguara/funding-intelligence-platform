"""Controlled vocabularies shared by organization profiles and funding opportunities."""

SECTORS: dict[str, str] = {
    "agriculture": "Agricultura e segurança alimentar",
    "fisheries": "Pescas e economia azul",
    "health": "Saúde",
    "education": "Educação",
    "energy": "Energia",
    "water_sanitation": "Água e saneamento",
    "climate_environment": "Clima e ambiente",
    "technology": "Tecnologia e inovação",
    "financial_inclusion": "Inclusão financeira",
    "gender_equality": "Igualdade de género",
    "youth": "Juventude e emprego",
    "governance": "Governação e sociedade civil",
    "infrastructure": "Infra-estruturas",
    "culture_tourism": "Cultura e turismo",
    "humanitarian": "Acção humanitária",
    "other": "Outro",
}

ORG_TYPES: dict[str, str] = {
    "ngo": "ONG / associação",
    "startup": "Startup",
    "sme": "PME",
    "cooperative": "Cooperativa",
    "public": "Entidade pública",
    "academic": "Universidade / investigação",
    "individual": "Empreendedor individual",
    "other": "Outro",
}

FUNDING_TYPES: dict[str, str] = {
    "grant": "Subvenção (grant)",
    "loan": "Crédito / empréstimo",
    "equity": "Investimento (equity)",
    "prize": "Prémio / concurso",
    "technical_assistance": "Assistência técnica",
    "other": "Outro",
}
