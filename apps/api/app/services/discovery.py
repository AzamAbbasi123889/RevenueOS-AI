import os
import re
from urllib.parse import urlsplit

import httpx
from fastapi import HTTPException

from ..models import Company, Contact


def discover(db, workspace_id, plan):
    limit = min(plan["limit"], 20)
    try:
        response = httpx.post(
            "https://api.tavily.com/search",
            headers={"Authorization": "Bearer " + os.environ["TAVILY_API_KEY"]},
            json={"query": plan["goal"][:390] + " official company websites",
                  "max_results": 20, "exclude_domains": [
                      "wellfound.com", "ukaijobs.co.uk", "meetfrank.com", "linkedin.com", "wikipedia.org", "indeed.com", "glassdoor.com",
                      "clutch.co", "crunchbase.com", "reddit.com", "g2.com", "youtube.com"]},
            timeout=30,
        )
        response.raise_for_status()
        results = response.json()["results"]
    except (httpx.HTTPError, ValueError, KeyError) as error:
        raise HTTPException(502, "Live search failed. Check Tavily access and retry approval.") from error

    companies = {}
    for result in results:
        if len(companies) >= limit:
            break
        url = result["url"]
        parsed = urlsplit(url)
        domain = (parsed.hostname or "").removeprefix("www.")
        if parsed.scheme != "https" or not domain or domain in companies:
            continue
        company = db.query(Company).filter_by(workspace_id=workspace_id, domain=domain).first()
        if company and company.is_synthetic:
            continue
        if not company:
            company = Company(workspace_id=workspace_id, domain=domain,
                              name=domain, website="https://" + domain,
                              description=result.get("content", "")[:2000], source_urls=[url])
            db.add(company)
        companies[domain] = company
        published = re.search(
            r"(?<![\w.+-])(?:sales|hello|info|contact|enquiries)@" + re.escape(domain) + r"(?![\w.-])",
            result.get("content", ""), re.IGNORECASE,
        )
        if published:
            link_mailbox(db, company, published.group(), url)
    db.flush()
    return list(companies.values())


def link_mailbox(db, company, email, source):
    email = email.lower()
    existing = db.query(Contact).filter_by(workspace_id=company.workspace_id, email=email).first()
    if existing:
        return existing if existing.company_id == company.id else None
    contact = Contact(workspace_id=company.workspace_id, company_id=company.id,
                      first_name="Team", last_name="", email=email)
    db.add(contact)
    company.source_urls = [source] + [url for url in company.source_urls if url != source]
    return contact
