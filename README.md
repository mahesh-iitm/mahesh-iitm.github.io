# mahesh-iitm.github.io

Personal website of Prof. Mahesh V. Panchagnula, IIT Madras.

- `index.html`: the whole site (one page).
- `publications.json`: publication list, refreshed every Monday by `.github/workflows/publications.yml`, which runs `scripts/update_publications.py` against OpenAlex (author A5012495817, ORCID 0000-0003-2943-6900).
- To refresh now: Actions tab, "Update publications", "Run workflow".
- If a paper is missing, add it to your ORCID record; OpenAlex picks it up, and the next weekly run adds it here.
