"""Turn a pollster's breakdown column into a group written the way LGM-1 was trained.

Wordings follow the training data (README, experiments/t14_data.py, t19_data.py, t22_opinionqa.py, t28_data.py):
"US adults aged 18-29", "US adults who consider themselves liberal", "US adults who identify as Democrats",
"adults in Britain", "adults in Denmark". Columns with no sensible group (vote intention, sub-samples defined by
the question itself, mixed-country columns) map to None and are dropped, and the drop is counted in build.py.
Returns (group, trait); trait names the breakdown, used for "who disagrees".
"""
import re

GroupKey = tuple[str, str]  # (group wording, trait)

US_RACE = {"Hispanic or Latino of any race": "Hispanic", "White or Caucasian": "White",
           "Black or African American": "Black", "Asian": "Asian"}
US_EDU = {"High school or less": "with a high school education or less",
          "Vocational/technical school": "with a vocational or technical school education",
          "Associate Degree/some college": "with some college or an associate degree",
          "College graduate": "with a college degree", "Postgraduate or higher": "with a postgraduate degree"}
US_PARTY = {"Democrat": "Democrats", "Republican": "Republicans", "Independent/other": "Independents"}
US_REGION = {"Northeast", "South", "Midwest", "West"}

UK_VOTE = {"Conservative": "Conservative", "Labour": "Labour", "Liberal Democrat": "Liberal Democrat",
           "Lib Dems": "Liberal Democrat", "The Green Party": "Green", "Green": "Green", "Reform UK": "Reform UK"}
UK_NATIONS = {"Scotland": "adults in Scotland", "Wales": "adults in Wales", "Northern Ireland": "adults in Northern Ireland",
              "Greater London": "adults in London", "London": "adults in London"}
UK_REGIONS = {"East Midlands": "the East Midlands", "East of England": "the East of England",
              "North East England": "the North East of England", "North West England": "the North West of England",
              "South East England": "the South East of England", "South West England": "the South West of England",
              "West Midlands": "the West Midlands", "Yorkshire and the Humber": "Yorkshire and the Humber",
              "North": "the North of England", "Mids": "the Midlands", "South": "the South of England"}
MARKETS = {"UK": "workers in Britain", "US": "US workers", "Denmark": "workers in Denmark", "India": "workers in India"}


def _age(label: str) -> str | None:
    m = re.match(r"^(\d\d)\s*-\s*(\d\d)(?: years)?$|^(\d\d)\+$|^70 or more years$|^(\d\d) or (?:more|over)", label)
    if not m:
        return None
    if label.startswith("70 or more"):
        return "70+"
    return f"{m[1]}-{m[2]}" if m[1] else f"{m[3] or m[4]}+"


def us(category: str, label: str, place: str = "US") -> GroupKey | None:
    """Emerson columns. place is "US" or a state name ("Kansas")."""
    base = "US adults" if place == "US" else f"adults in {place}"
    cat = category.lower()
    if category == "Total":
        return base, "all"
    if "party registration" in cat and label in US_PARTY:
        return f"{base} who identify as {US_PARTY[label]}", "party"
    if "2024 presidential" in cat and label in ("Kamala Harris", "Donald Trump"):
        return f"{base} who voted for {label} in 2024", "vote2024"
    if "ethnicity" in cat and label in US_RACE:
        return f"{base} who are {US_RACE[label]}", "race"
    if "age range" in cat and (a := _age(label)):
        return f"{base} aged {a}", "age"
    if "education" in cat and label in US_EDU:
        return f"{base} {US_EDU[label]}", "education"
    if "gender" in cat and label in ("Male", "Female"):
        noun = "men" if label == "Male" else "women"
        return (f"US {noun}" if place == "US" else f"{noun} in {place}"), "sex"
    if category == "Region" and label in US_REGION and place == "US":
        return f"US adults living in the {label}", "region"
    return None


def uk(category: str, label: str) -> GroupKey | None:
    """More in Common and Opinium columns ("Headline VI" is current vote intention: not a group, skipped)."""
    cat = category.lower()
    if category == "Total":
        return "adults in Britain", "all"
    if cat == "gender" and label in ("Male", "Female"):
        return ("men in Britain" if label == "Male" else "women in Britain"), "sex"
    if cat in ("age_grouped", "age") and (a := _age(label)):
        return f"adults in Britain aged {a}", "age"
    if cat == "region":
        if label in UK_NATIONS:
            return UK_NATIONS[label], "region"
        if label in UK_REGIONS:
            return f"adults in Britain living in {UK_REGIONS[label]}", "region"
    if cat == "degree" and label in ("Degree", "No degree"):
        return ("adults in Britain with a degree" if label == "Degree" else "adults in Britain without a degree"), "education"
    if cat in ("ge2024_grouped", "2024 vote") and label in UK_VOTE:
        return f"adults in Britain who voted {UK_VOTE[label]} in 2024", "vote2024"
    if cat == "ge2024_grouped" and label.startswith("I did not vote"):
        return "adults in Britain who did not vote in 2024", "vote2024"
    if cat == "eu ref vote" and label in ("Remain", "Leave"):
        return f"adults in Britain who voted {label} in 2016", "euref"
    return None


def market(category: str, label: str) -> GroupKey | None:
    """DeepMind four-market tables: only the per-country columns are groups (the rest pool four countries)."""
    if category == "market" and label in MARKETS:
        return MARKETS[label], "country"
    return None


def for_doc(geo: str, category: str, label: str) -> GroupKey | None:
    if geo == "Britain":
        return uk(category, label)
    if geo == "4-market":
        return market(category, label)
    return us(category, label, geo)
