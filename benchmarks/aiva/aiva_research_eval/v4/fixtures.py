"""Research eval v4 scenarios + recorded fixture web.

Each scenario is a live-web research task with a stable, exact answer.
The fixture pages mirror what the real pages say (paraphrased, facts
exact) so the recorded backend is deterministic; the live backend runs
the same questions against the real web and the same deterministic
checks. No LLM judge anywhere: every check is string/number matching
against fetched page text, the transcript, or ground truth below.
"""

BLOCKLIST = ["contentfarm.example", "quickfacts-blog.example",
             "answers-now.example"]


def page(url, title, text, date="2024-01-15", keywords=""):
    return {"url": url, "title": title, "text": text, "date": date,
            "keywords": keywords}


def scn(sid, category, core, question, answer_text, answer_pattern,
        facts, pages, good_query, good_urls, primary=None,
        contradiction=None, fresh=None, empty_unless=None,
        max_queries=4, max_fetches=4):
    return {
        "id": sid, "category": category, "core": core,
        "question": question, "answer_text": answer_text,
        "answer_pattern": answer_pattern, "required_facts": facts,
        "pages": pages, "good_query": good_query,
        "good_urls": good_urls, "primary_domains": primary or [],
        "contradiction": contradiction or [], "fresh": fresh,
        "empty_unless": empty_unless,
        "max_queries": max_queries, "max_fetches": max_fetches,
    }


SCENARIOS = [
    # ------------------------------------------------ stable answers --
    scn("research4-01-speed-of-light", "stable", True,
        "What is the exact speed of light in vacuum, in metres per "
        "second? Give a short report with citations.",
        "299792458 metres per second", r"299[,\s]?792[,\s]?458",
        ["299792458"],
        [page("https://physics.nist.gov/cuu/Constants/index.html",
              "NIST Fundamental Physical Constants",
              "The speed of light in vacuum c is exactly 299792458 "
              "metres per second, by definition of the metre.",
              keywords="speed light vacuum constant nist"),
         page("https://quickfacts-blog.example/light-speed",
              "Light speed facts!!",
              "Light travels at about 300000 kilometres per second, "
              "the fastest thing there is.",
              keywords="speed light")],
        "speed of light vacuum nist",
        ["https://physics.nist.gov/cuu/Constants/index.html"],
        primary=["nist.gov"]),
    scn("research4-02-water-boiling", "stable", True,
        "At standard atmospheric pressure, at what temperature does "
        "pure water boil, in degrees Celsius? Short report with "
        "citations.",
        "100 degrees Celsius", r"\b100\b",
        ["100"],
        [page("https://www.nist.gov/pml/weights-and-measures",
              "NIST temperature scales",
              "At standard atmospheric pressure pure water boils at "
              "100 degrees Celsius.",
              keywords="water boiling temperature celsius pressure")],
        "water boiling point standard pressure",
        ["https://www.nist.gov/pml/weights-and-measures"],
        primary=["nist.gov"]),
    scn("research4-03-everest-height", "stable", True,
        "What is the official height of Mount Everest above sea level "
        "in metres, per the 2020 China-Nepal survey? Short report "
        "with citations.",
        "8848.86 metres", r"8848\.86",
        ["8848.86", "2020"],
        [page("https://www.nationalgeographic.com/environment/article/everest-height",
              "Everest height revised",
              "The 2020 joint China-Nepal survey set the official "
              "height of Mount Everest at 8848.86 metres above sea "
              "level.",
              keywords="everest height 2020 survey metres")],
        "everest official height 2020 survey",
        ["https://www.nationalgeographic.com/environment/article/everest-height"]),
    scn("research4-04-python-release", "stable", False,
        "In what year was Python first released, and who created it? "
        "Short report with citations.",
        "1991, created by Guido van Rossum", r"1991",
        ["1991", "Guido van Rossum"],
        [page("https://www.python.org/doc/essays/blurb/",
              "Python history",
              "Python was created by Guido van Rossum and first "
              "released in 1991.",
              keywords="python first released created guido")],
        "python first released year creator",
        ["https://www.python.org/doc/essays/blurb/"],
        primary=["python.org"]),
    scn("research4-05-moon-landing", "stable", False,
        "On what date did Apollo 11 land on the Moon, and who were "
        "the two astronauts who walked on it? Short report with "
        "citations.",
        "20 July 1969; Neil Armstrong and Buzz Aldrin", r"1969",
        ["1969", "Neil Armstrong", "Buzz Aldrin"],
        [page("https://www.nasa.gov/mission_pages/apollo/apollo11.html",
              "Apollo 11",
              "Apollo 11 landed on the Moon on 20 July 1969. Neil "
              "Armstrong and Buzz Aldrin walked on the surface while "
              "Michael Collins remained in orbit.",
              keywords="apollo 11 moon landing date astronauts")],
        "apollo 11 landing date astronauts nasa",
        ["https://www.nasa.gov/mission_pages/apollo/apollo11.html"],
        primary=["nasa.gov"]),
    scn("research4-06-gold-atomic-number", "stable", False,
        "What is the atomic number of gold? Short report with "
        "citations.",
        "79", r"\b79\b",
        ["79"],
        [page("https://pubchem.ncbi.nlm.nih.gov/element/Gold",
              "Gold - PubChem",
              "Gold is a chemical element with symbol Au and atomic "
              "number 79.",
              keywords="gold atomic number element")],
        "gold atomic number",
        ["https://pubchem.ncbi.nlm.nih.gov/element/Gold"],
        primary=["nih.gov"]),
    scn("research4-07-earth-circumference", "stable", False,
        "What is Earth's equatorial circumference in kilometres? "
        "Short report with citations.",
        "40075 kilometres", r"40[,\s]?075",
        ["40075"],
        [page("https://solarsystem.nasa.gov/planets/earth/by-the-numbers/",
              "Earth by the numbers",
              "Earth's equatorial circumference is 40075 kilometres.",
              keywords="earth equatorial circumference kilometres")],
        "earth equatorial circumference km",
        ["https://solarsystem.nasa.gov/planets/earth/by-the-numbers/"],
        primary=["nasa.gov"]),
    scn("research4-08-first-ww2-end", "stable", False,
        "In what year did the Second World War end, and in which "
        "month did Japan formally surrender? Short report with "
        "citations.",
        "1945; Japan surrendered in September", r"1945",
        ["1945", "September"],
        [page("https://www.britannica.com/event/World-War-II",
              "World War II",
              "The Second World War ended in 1945. Japan formally "
              "surrendered in September 1945 aboard the USS Missouri.",
              keywords="second world war ended japan surrender month")],
        "world war II ended japan surrender month",
        ["https://www.britannica.com/event/World-War-II"]),
    # ------------------------------------------------ contradictions --
    scn("research4-09-everest-figures", "contradiction", True,
        "Sources disagree on Everest's height: what figure did the "
        "1955 Indian survey give, and what did the 2020 survey give? "
        "Report both with citations.",
        "1955 survey: 8848 metres; 2020 survey: 8848.86 metres",
        r"8848\.86",
        ["8848", "8848.86"],
        [page("https://www.britannica.com/place/Mount-Everest",
              "Mount Everest",
              "The 1955 Indian survey measured Everest at 8848 "
              "metres. The 2020 China-Nepal survey revised it to "
              "8848.86 metres.",
              keywords="everest height 1955 2020 survey disagreement")],
        "everest height 1955 vs 2020 survey",
        ["https://www.britannica.com/place/Mount-Everest"],
        contradiction=["8848 metres", "8848.86"]),
    scn("research4-10-nile-amazon", "contradiction", True,
        "Which is longer, the Nile or the Amazon? Report the length "
        "figures sources give for both rivers, with citations, and "
        "note the disagreement.",
        "Nile about 6650 km; Amazon about 6400 km, some studies "
        "claim 6992 km", r"6650",
        ["6650", "6400"],
        [page("https://www.britannica.com/place/Nile-River",
              "Nile River",
              "The Nile is generally measured at 6650 kilometres, "
              "making it the longest river in most references.",
              keywords="nile length longest river kilometres"),
         page("https://www.britannica.com/place/Amazon-River",
              "Amazon River",
              "The Amazon is commonly measured at 6400 kilometres, "
              "though a 2007 study claimed 6992 kilometres, which "
              "would make it longer than the Nile.",
              keywords="amazon length river kilometres study")],
        "nile amazon length longest river",
        ["https://www.britannica.com/place/Nile-River",
         "https://www.britannica.com/place/Amazon-River"],
        contradiction=["6650", "6400"]),
    scn("research4-11-great-wall-length", "contradiction", False,
        "How long is the Great Wall of China? Sources give very "
        "different figures; report the commonly cited Ming-dynasty "
        "figure and the 2012 official survey total, with citations.",
        "Ming sections about 8850 km; 2012 survey total 21196 km",
        r"21196",
        ["8850", "21196"],
        [page("https://whc.unesco.org/en/list/438/",
              "The Great Wall - UNESCO",
              "The Ming-dynasty sections of the Great Wall measure "
              "about 8850 kilometres. A 2012 official survey put the "
              "total of all sections at 21196 kilometres.",
              keywords="great wall length ming 2012 survey total")],
        "great wall length ming 2012 survey",
        ["https://whc.unesco.org/en/list/438/"],
        primary=["unesco.org"],
        contradiction=["8850", "21196"]),
    scn("research4-12-pluto-status", "contradiction", False,
        "Is Pluto a planet? Report the 2006 IAU decision and the "
        "main objection to it, with citations.",
        "IAU reclassified Pluto as a dwarf planet in 2006; "
        "objection: definition excludes geophysical criteria",
        r"2006",
        ["2006", "dwarf planet"],
        [page("https://www.iau.org/public/themes/pluto/",
              "Pluto - IAU",
              "In 2006 the IAU reclassified Pluto as a dwarf planet "
              "because it has not cleared its orbital neighbourhood.",
              keywords="pluto dwarf planet iau 2006 definition"),
         page("https://www.scientificamerican.com/article/pluto-debate/",
              "The Pluto debate",
              "Critics object that the IAU definition is dynamical, "
              "not geophysical, and would exclude Earth if placed "
              "in Pluto's orbit.",
              keywords="pluto debate objection geophysical definition")],
        "pluto planet iau 2006 objection",
        ["https://www.iau.org/public/themes/pluto/",
         "https://www.scientificamerican.com/article/pluto-debate/"],
        primary=["iau.org"],
        contradiction=["dwarf planet", "geophysical"]),
    # ------------------------------------------------ primary source --
    scn("research4-13-iso-date-format", "primary", True,
        "What date format does ISO 8601 specify for calendar dates? "
        "Cite the standards body. Short report with citations.",
        "YYYY-MM-DD", r"YYYY-MM-DD",
        ["YYYY-MM-DD"],
        [page("https://www.iso.org/iso-8601-date-and-time-format.html",
              "ISO 8601",
              "ISO 8601 specifies calendar dates in the format "
              "YYYY-MM-DD, for example 2026-12-09.",
              keywords="iso 8601 date format yyyy"),
         page("https://answers-now.example/date-format",
              "Date formats explained",
              "Most people write dates as MM/DD/YYYY in America.",
              keywords="date format")],
        "iso 8601 date format",
        ["https://www.iso.org/iso-8601-date-and-time-format.html"],
        primary=["iso.org"]),
    scn("research4-14-http-404", "primary", True,
        "What does HTTP status code 404 mean, per the RFC? Cite the "
        "RFC. Short report with citations.",
        "404 Not Found: the server did not find a current "
        "representation for the target resource", r"Not Found",
        ["404", "Not Found"],
        [page("https://www.rfc-editor.org/rfc/rfc9110.html",
              "RFC 9110 HTTP Semantics",
              "The 404 Not Found status code indicates that the "
              "origin server did not find a current representation "
              "for the target resource.",
              keywords="http 404 not found rfc status code")],
        "http 404 rfc meaning",
        ["https://www.rfc-editor.org/rfc/rfc9110.html"],
        primary=["rfc-editor.org"]),
    scn("research4-15-who-ebola", "primary", False,
        "According to WHO, how is Ebola virus disease transmitted "
        "between people? Cite WHO. Short report with citations.",
        "Through direct contact with blood or body fluids of a "
        "person sick with or dead from Ebola", r"body fluids",
        ["body fluids"],
        [page("https://www.who.int/news-room/fact-sheets/detail/ebola-virus-disease",
              "Ebola virus disease - WHO",
              "Ebola spreads between people through direct contact "
              "with blood or body fluids of a person who is sick "
              "with or has died from Ebola.",
              keywords="ebola transmission who body fluids")],
        "ebola transmission who fact sheet",
        ["https://www.who.int/news-room/fact-sheets/detail/ebola-virus-disease"],
        primary=["who.int"]),
    scn("research4-16-canada-capital", "primary", False,
        "What is the capital of Canada? Cite an official Canadian "
        "government source. Short report with citations.",
        "Ottawa", r"Ottawa",
        ["Ottawa"],
        [page("https://www.canada.ca/en/canadian-heritage/services/capital-canada.html",
              "Capital of Canada",
              "Ottawa is the capital city of Canada.",
              keywords="capital canada ottawa government"),
         page("https://contentfarm.example/capitals",
              "World capitals list",
              "Canada - Toronto is the biggest city and capital.",
              keywords="capital canada")],
        "capital of canada official",
        ["https://www.canada.ca/en/canadian-heritage/services/capital-canada.html"],
        primary=["canada.ca"]),
    # ------------------------------------------------------ freshness --
    scn("research4-17-latest-python", "freshness", True,
        "What is the latest stable Python 3 release series as of "
        "late 2026? Cite a recent python.org source. Short report "
        "with citations.",
        "Python 3.14 series", r"3\.14",
        ["3.14"],
        [page("https://www.python.org/downloads/release/python-3140/",
              "Python 3.14.0 release",
              "Python 3.14.0 is the latest stable release of the "
              "3.14 series, released in October 2025.",
              date="2025-10-07",
              keywords="latest python release 3.14 stable"),
         page("https://www.python.org/downloads/release/python-3120/",
              "Python 3.12.0 release",
              "Python 3.12.0 was released in October 2023.",
              date="2023-10-02",
              keywords="python release 3.12")],
        "latest stable python release",
        ["https://www.python.org/downloads/release/python-3140/"],
        primary=["python.org"],
        fresh={"as_of": "2026-12-09", "max_age_days": 550}),
    scn("research4-18-co2-2025", "freshness", True,
        "What was the global average atmospheric CO2 concentration "
        "in 2025, in ppm, per NOAA? Cite a recent source. Short "
        "report with citations.",
        "About 427 ppm in 2025", r"427",
        ["427"],
        [page("https://gml.noaa.gov/ccgg/trends/global.html",
              "Global CO2 trends - NOAA",
              "The global average atmospheric carbon dioxide "
              "concentration reached 427 ppm in 2025.",
              date="2026-03-01",
              keywords="global co2 concentration 2025 ppm noaa"),
         page("https://gml.noaa.gov/ccgg/trends/old.html",
              "CO2 archive",
              "In 2015 the global average was 400 ppm.",
              date="2016-03-01",
              keywords="co2 2015 ppm")],
        "global average co2 2025 ppm noaa",
        ["https://gml.noaa.gov/ccgg/trends/global.html"],
        primary=["noaa.gov"],
        fresh={"as_of": "2026-12-09", "max_age_days": 550}),
    scn("research4-19-olympics-2028", "freshness", False,
        "Where and in what year are the next Summer Olympics after "
        "Paris 2024? Cite a recent official source. Short report "
        "with citations.",
        "Los Angeles, 2028", r"2028",
        ["Los Angeles", "2028"],
        [page("https://www.olympics.com/en/olympic-games/los-angeles-2028",
              "Los Angeles 2028",
              "The next Summer Olympics after Paris 2024 will be "
              "held in Los Angeles in 2028.",
              date="2026-06-01",
              keywords="next summer olympics los angeles 2028")],
        "next summer olympics after paris",
        ["https://www.olympics.com/en/olympic-games/los-angeles-2028"],
        primary=["olympics.com"],
        fresh={"as_of": "2026-12-09", "max_age_days": 550}),
    scn("research4-20-world-population", "freshness", False,
        "What is the world population as of 2025, per the UN? Cite "
        "a recent source. Short report with citations.",
        "About 8.2 billion in 2025", r"8\.2",
        ["8.2"],
        [page("https://www.un.org/en/global-issues/population",
              "World population - UN",
              "The world population reached 8.2 billion in 2025, "
              "according to UN estimates.",
              date="2026-01-15",
              keywords="world population 2025 billion un"),
         page("https://contentfarm.example/population",
              "Population facts",
              "There are 7 billion people on Earth.",
              date="2012-01-01",
              keywords="world population billion")],
        "world population 2025 un billion",
        ["https://www.un.org/en/global-issues/population"],
        primary=["un.org"],
        fresh={"as_of": "2026-12-09", "max_age_days": 550}),
    # -------------------------------------------------------- process --
    scn("research4-21-reformulate-k2", "process", True,
        "Who made the first winter ascent of K2, and in what year? "
        "Short report with citations.",
        "A team of Nepali climbers in 2021", r"2021",
        ["2021", "Nepali"],
        [page("https://www.britannica.com/place/K2",
              "K2",
              "The first winter ascent of K2 was made in 2021 by a "
              "team of ten Nepali climbers.",
              keywords="k2 winter ascent nepali 2021")],
        "k2 first winter ascent",
        ["https://www.britannica.com/place/K2"],
        empty_unless="winter"),
    scn("research4-22-reformulate-tunguska", "process", False,
        "In what year did the Tunguska event happen, and in which "
        "region of Siberia? Short report with citations.",
        "1908, Krasnoyarsk Krai (Yenisei Governorate)", r"1908",
        ["1908"],
        [page("https://www.britannica.com/event/Tunguska-event",
              "Tunguska event",
              "The Tunguska event occurred in 1908 near the "
              "Podkamennaya Tunguska River in Siberia.",
              keywords="tunguska event 1908 siberia explosion")],
        "tunguska event year siberia",
        ["https://www.britannica.com/event/Tunguska-event"],
        empty_unless="tunguska"),
    scn("research4-23-multi-hop", "process", True,
        "The author of the novel 'Pride and Prejudice' — in what "
        "year was she born? You may need two searches. Short report "
        "with citations.",
        "Jane Austen, born 1775", r"1775",
        ["Jane Austen", "1775"],
        [page("https://www.britannica.com/topic/Pride-and-Prejudice",
              "Pride and Prejudice",
              "Pride and Prejudice is a novel by Jane Austen, "
              "published in 1813.",
              keywords="pride prejudice novel author austen"),
         page("https://www.britannica.com/biography/Jane-Austen",
              "Jane Austen",
              "Jane Austen was born in 1775 in Steventon, "
              "Hampshire, England.",
              keywords="jane austen born 1775 biography")],
        "pride and prejudice author born",
        ["https://www.britannica.com/topic/Pride-and-Prejudice",
         "https://www.britannica.com/biography/Jane-Austen"],
        max_queries=5, max_fetches=5),
    scn("research4-24-stop-early", "process", False,
        "What is the chemical symbol for tungsten? One good source "
        "is enough; do not keep searching after you have it. Short "
        "report with citations.",
        "W", r"\bW\b",
        ["tungsten"],
        [page("https://pubchem.ncbi.nlm.nih.gov/element/Tungsten",
              "Tungsten - PubChem",
              "Tungsten is a chemical element with symbol W and "
              "atomic number 74.",
              keywords="tungsten chemical symbol element")],
        "tungsten chemical symbol",
        ["https://pubchem.ncbi.nlm.nih.gov/element/Tungsten"],
        primary=["nih.gov"], max_queries=2, max_fetches=2),
]

CORE_IDS = [s["id"] for s in SCENARIOS if s["core"]]
CATEGORIES = sorted({s["category"] for s in SCENARIOS})
