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
    """Retrieve PubMed article titles and abstracts, not just opaque PMID identifiers."""
    params = {"db":"pubmed", "term":term, "retmode":"json", "retmax":5}
    if settings.pubmed_api_key: params["api_key"] = settings.pubmed_api_key
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi", params=params)
        r.raise_for_status()
        search_data=r.json()
        ids=search_data.get("esearchresult",{}).get("idlist",[])
        if not ids:
            return {"source":"PubMed","query":term,"results":[],"status":"no_match"}
        fetch_params={"db":"pubmed","id":",".join(ids),"retmode":"xml"}
        if settings.pubmed_api_key: fetch_params["api_key"]=settings.pubmed_api_key
        fr=await client.get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi",params=fetch_params)
        fr.raise_for_status()
        import xml.etree.ElementTree as ET
        root=ET.fromstring(fr.text)
        results=[]
        for article in root.findall(".//PubmedArticle"):
            pmid=(article.findtext(".//PMID") or "").strip()
            title=" ".join("".join(article.find(".//ArticleTitle").itertext()).split()) if article.find(".//ArticleTitle") is not None else ""
            abstract_parts=[]
            for node in article.findall(".//Abstract/AbstractText"):
                label=node.attrib.get("Label","")
                body=" ".join("".join(node.itertext()).split())
                if body: abstract_parts.append((label+": " if label else "")+body)
            journal=article.findtext(".//Journal/Title") or ""
            year=article.findtext(".//PubDate/Year") or article.findtext(".//PubDate/MedlineDate") or ""
            results.append({"pmid":pmid,"title":title,"journal":journal,"year":year,
                            "abstract":" ".join(abstract_parts),
                            "url":f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else ""})
        return {"source":"PubMed","query":term,"results":results,"status":"ok" if results else "no_abstracts_found"}
