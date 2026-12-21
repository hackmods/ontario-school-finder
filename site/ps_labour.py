"""Public labour context and apprenticeship history for the Ontario pilot."""
from pipeline import career_paths as cp, ps_labour, ps_labour_trades

LABOUR = "/postsecondary/labour/"
TRADES = "/postsecondary/trades/"


def render(site, page, hub, paths):
    from i18n import _

    labour = ps_labour.load()
    trades = ps_labour_trades.load()
    career_paths = {"32101": "/postsecondary/careers/practical-nursing/", "72200": "/postsecondary/careers/electrician/",
                    **{c["noc"]: f"/postsecondary/careers/{c['id']}/" for c in cp.careers()}}
    for path in (LABOUR, TRADES):
        paths["program-browse"].append(path)
    title = _("Labour market and career outlooks")
    page(LABOUR, title, "ps-labour", "ps-labour.html",
         [(hub, "/postsecondary/"), (title, None)],
         _("Explore wages, regional employment outlooks and Canadian projections for {n} occupation groups.", n=len(labour["occupations"])),
         heading=title, labour=labour, career_paths=career_paths)
    title = _("Ontario apprenticeships and trades")
    page(TRADES, title, "ps-trades", "ps-labour-trades.html",
         [(hub, "/postsecondary/"), (title, None)],
         _("Explore Ontario trade-group histories and the construction and maintenance electrician pathway."),
         heading=title, trades=trades)
