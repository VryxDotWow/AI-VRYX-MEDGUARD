import httpx
from app.settings import settings

async def rxnorm_search(term: str) -> dict:
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get("https://rxnav.nlm.nih.gov/REST/drugs.json", params={"name": term})
        r.raise_for_status(); return r.json()

async def openfda_label_search(term: str) -> dict:
    # Search both generic and brand names; FDA label text is source evidence, not a personalized interaction checker.
    safe = term.replace('"', '')
    params = {"search": f'openfda.generic_name:"{safe}" OR openfda.brand_name:"{safe}"', "limit": 3}
    if settings.openfda_api_key: params["api_key"] = settings.openfda_api_key
    async with httpx.AsyncClient(timeout=25) as client:
        r = await client.get("https://api.fda.gov/drug/label.json", params=params)
        if r.status_code == 404: return {"results": [], "source": "openFDA", "status": "no_match"}
        r.raise_for_status(); return r.json()

async def pubmed_search(term: str) -> dict:
    params = {"db":"pubmed", "term":term, "retmode":"json", "retmax":5}
    if settings.pubmed_api_key: params["api_key"] = settings.pubmed_api_key
    async with httpx.AsyncClient(timeout=25) as client:
        r = await client.get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi", params=params)
        r.raise_for_status(); return r.json()
