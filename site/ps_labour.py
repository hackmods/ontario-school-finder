"""Public labour context and apprenticeship history for the Ontario pilot."""
from pipeline import ps_labour, ps_labour_trades

LABOUR = "/postsecondary/labour/"
TRADES = "/postsecondary/trades/"


def render(site, page, hub, paths):
    from i18n import _

    labour = ps_labour.load()
    trades = ps_labour_trades.load()
    for path in (LABOUR, TRADES):
        paths["program-browse"].append(path)
    title = _("Labour market and career outlooks")
    page(LABOUR, title, "ps-labour", "ps-labour.html",
         [(hub, "/postsecondary/"), (title, None)],
         _("Explore wages, regional employment outlooks and Canadian projections for two pilot occupations."),
         heading=title, labour=labour)
    title = _("Ontario apprenticeships and trades")
    page(TRADES, title, "ps-trades", "ps-labour-trades.html",
         [(hub, "/postsecondary/"), (title, None)],
         _("Explore Ontario trade-group histories and the construction and maintenance electrician pathway."),
         heading=title, trades=trades)
