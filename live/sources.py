"""Every poll document the fresh-poll test reads, with its terms check.

A document is in only if its results were first published after 2026-10-29 (LGM-1 finished training that day).
Each entry names the file we download, the page that links it (the citation), and the dates. Field dates are
taken from the pollster's own release or the table's cover page.

Sources checked and left out (see README.md):
  YouGov    public-data licence forbids bots/scripts extracting its data and automated data mining.
  Ipsos     site terms forbid downloading or reproducing anything without written permission.
  Gallup    robots.txt allows AI agents only PDFs; no post-10-29 crosstabs found.
  Quinnipiac  no release after 2026-10-21.
  Marquette   site timed out; latest crosstabs predate the window.
"""
from dataclasses import dataclass, field

CUTOFF = "2026-10-29"


@dataclass(frozen=True)
class Doc:
    key: str             # short id, also the cache file name stem
    source: str          # pollster
    fmt: str             # parser: emerson | mic | opinium | pew
    url: str             # file we download
    page: str            # page that publishes / links it
    published: str       # first publication date (release date or upload date of the table file)
    field: tuple[str, str]
    population: str      # who was sampled, in the pollster's words
    geo: str             # US | Kansas | Britain | 4-market
    notes: str = ""
    skip_tables: tuple[str, ...] = field(default=())


EMERSON_TERMS = "robots.txt allows all (crawl-delay 10); no terms of use beyond a privacy policy; crosstabs linked from each release"
MIC_TERMS = "robots.txt allows all; tables published under British Polling Council rules; no terms of use restricting reuse"
OPINIUM_TERMS = "robots.txt allows all; site terms cover panel members only; tables published under BPC rules"
PEW_TERMS = "robots.txt Content-Signal ai-input=yes and explicit Allow for /*.md extraction endpoints (llms.txt)"

MIC = "https://www.moreincommon.org.uk/wp-content/uploads/2026/11/"
MIC_PAGE = "https://www.moreincommon.org.uk/polling-tables/"
OPI = "https://www.opinium.com/wp-content/uploads/"
OPI_PAGE = "https://www.opinium.com/polling-tables-archive/"

DOCS: list[Doc] = [
    Doc("emerson_national_2026-10", "Emerson College Polling", "emerson",
        "https://docs.google.com/spreadsheets/d/1LK-sn229somRxouNr_bA4DxoKdq85GAf/export?format=xlsx",
        "https://emersoncollegepolling.com/october-2026-national-poll-democrats-hold-10-point-midterm-advantage/",
        "2026-10-30", ("2026-10-24", "2026-10-26"), "US likely voters", "US"),
    Doc("emerson_kansas_2026-10", "Emerson College Polling", "emerson",
        "https://docs.google.com/spreadsheets/d/1Fsg1YqnPjM1kKMkAQIhpoBRW3J1vwCH0/export?format=xlsx",
        "https://emersoncollegepolling.com/october-2026-kansas-poll-hamilton-maintains-edge-over-marshall/",
        "2026-10-30", ("2026-10-26", "2026-10-28"), "Kansas likely voters", "Kansas"),
    Doc("31-10-to-01-11-Voting-Intention", "More in Common", "mic", MIC + "31-10-to-01-11-Voting-Intention.xlsx",
        MIC_PAGE, "2026-11-04", ("2026-10-31", "2026-11-01"), "GB adults", "Britain"),
    Doc("November-9th-Votingintention-1", "More in Common", "mic", MIC + "November-9th-Votingintention-1.xlsx",
        MIC_PAGE, "2026-11-10", ("2026-11-06", "2026-11-09"), "GB adults", "Britain"),
    Doc("favourability-grid_fawkes", "More in Common", "mic", MIC + "favourability-grid_fawkes.xlsx",
        MIC_PAGE, "2026-11-09", ("2026-10-31", "2026-11-01"), "GB adults", "Britain"),
    Doc("freedom-of-movement-experiment", "More in Common", "mic", MIC + "freedom-of-movement-experiment.xlsx",
        MIC_PAGE, "2026-11-09", ("2026-10-31", "2026-11-01"), "GB adults", "Britain",
        notes="split-sample experiment: the A and B wordings were each shown to half the sample"),
    Doc("midterms-gb-polling", "More in Common", "mic", MIC + "midterms-gb-polling.xlsx",
        MIC_PAGE, "2026-11-09", ("2026-10-31", "2026-11-01"), "GB adults", "Britain"),
    Doc("party-h2hs", "More in Common", "mic", MIC + "party-h2hs.xlsx",
        MIC_PAGE, "2026-11-09", ("2026-10-31", "2026-11-01"), "GB adults", "Britain"),
    Doc("POLITICIAN-CUT-THROUGH-TV-AND-SOCIAL-MEDIA", "More in Common", "mic",
        MIC + "POLITICIAN-CUT-THROUGH-TV-AND-SOCIAL-MEDIA.xlsx", MIC_PAGE, "2026-11-09", ("2026-10-31", "2026-11-01"), "GB adults", "Britain"),
    Doc("post-budget-snap-poll", "More in Common", "mic", MIC + "post-budget-snap-poll.xlsx",
        MIC_PAGE, "2026-11-02", ("2026-10-28", "2026-10-29"), "GB adults", "Britain"),
    Doc("26-06-Deepmind-4-market-Global-tables", "More in Common", "mic",
        MIC + "26-06-Deepmind-4-market-Global-tables.xlsx", MIC_PAGE, "2026-11-02", ("2026-05-21", "2026-06-11"),
        "workers (full or part time) in the UK, US, Denmark and India", "4-market",
        notes="fielded May-June 2026 for a client; tables first posted 2026-11-02. Old fieldwork: reported separately.",
        skip_tables=("industry_code", "employment1", "conjoint_importance", "conjoint_utilities", "ubi",
                     "ubi_conclusion")),
    Doc("UK31214-OEUK-Rosebank-Polling-UK-Nat-Rep-We-Tables", "Opinium", "opinium",
        OPI + "2026/11/UK31214-OEUK-Rosebank-Polling-UK-Nat-Rep-We-Tables.xlsx", OPI_PAGE, "2026-11-05", ("2026-10-28", "2026-10-30"),
        "UK adults", "Britain"),
    Doc("VI-2026-10-28-Opinium-Observer-Tables-Web-Tables-1403", "Opinium", "opinium",
        OPI + "2026/10/VI-2026-10-28-Opinium-Observer-Tables-Web-Tables-1403.xlsx", OPI_PAGE, "2026-10-31",
        ("2026-10-28", "2026-10-30"), "UK adults", "Britain",
        notes="HeadlineVI sheet is a derived headline figure, not a question asked", skip_tables=("HeadlineVI",)),
    Doc("VI-2026-11-04-Opinium-Observer-Web-Tables-1242", "Opinium", "opinium",
        OPI + "2026/11/VI-2026-11-04-Opinium-Observer-Web-Tables-1242.xlsx",
        "https://www.opinium.com/resource-center/voting-intention-4th-november-2026/", "2026-11-07",
        ("2026-11-04", "2026-11-06"), "UK adults", "Britain",
        notes="HeadlineVI sheet is a derived headline figure, not a question asked", skip_tables=("HeadlineVI",)),
    Doc("pew_lgbtq_online_communities", "Pew Research Center", "pew",
        "https://www.pewresearch.org/short-reads/2026/11/05/lgbtq-americans-stand-out-for-being-part-of-online-communities-finding-value-in-them.md",
        "https://www.pewresearch.org/short-reads/2026/11/05/lgbtq-americans-stand-out-for-being-part-of-online-communities-finding-value-in-them/",
        "2026-11-05", ("2026-05-26", "2026-06-01"), "US adults", "US"),
    Doc("pew_tech_power", "Pew Research Center", "pew",
        "https://www.pewresearch.org/short-reads/2026/11/06/majority-of-americans-say-social-media-companies-news-outlets-have-too-much-power-in-politics.md",
        "https://www.pewresearch.org/short-reads/2026/11/06/majority-of-americans-say-social-media-companies-news-outlets-have-too-much-power-in-politics/",
        "2026-11-06", ("2026-06-22", "2026-06-28"), "US adults", "US"),
    Doc("pew_media_criticism", "Pew Research Center", "pew",
        "https://www.pewresearch.org/short-reads/2026/11/02/majorities-in-both-parties-say-media-criticism-keeps-politicians-in-check.md",
        "https://www.pewresearch.org/short-reads/2026/11/02/majorities-in-both-parties-say-media-criticism-keeps-politicians-in-check/",
        "2026-11-02", ("2026-08-24", "2026-08-30"), "US adults", "US"),
    Doc("pew_trust_news", "Pew Research Center", "pew",
        "https://www.pewresearch.org/short-reads/2026/11/02/americans-trust-in-information-from-news-organizations-has-risen-in-the-past-year.md",
        "https://www.pewresearch.org/short-reads/2026/11/02/americans-trust-in-information-from-news-organizations-has-risen-in-the-past-year/",
        "2026-11-02", ("2026-09-14", "2026-09-20"), "US adults", "US"),
]

TERMS = {"Emerson College Polling": EMERSON_TERMS, "More in Common": MIC_TERMS, "Opinium": OPINIUM_TERMS,
         "Pew Research Center": PEW_TERMS}
