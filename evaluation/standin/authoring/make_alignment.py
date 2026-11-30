"""Writes alignment_round1.json: stand-in alignment grades for the 20 cases.

Each case is graded once against the prompt's rubric (coverage 40, evidence 40,
fit 20); the "after" grade is the same judgment re-read with the rewritten
bullets. Authored by Claude Code acting as the model, not by the Claude API.
"""

import json
from pathlib import Path

# (before key, after key, before score, after score, matched, missing, summary)
CASES = [
    ("986ee2fe78a0f5b0", "cb69e9071da5f6a8", 65, 67,
     ["Python", "SQL", "Git", "web services", "small team"], ["testing", "REST APIs", "data analysis"],
     "Your Flask and SQLite planner built with 3 teammates is solid evidence for Python, SQL, and Git. The posting also asks for testing and REST APIs, which the resume never mentions; add them if you have done them."),
    ("cc3b050dcb3c9ee8", "f9cf091b34ce1e96", 62, 64,
     ["spreadsheets", "data cleaning", "dashboards", "explain findings"], ["SQL queries", "business partners"],
     "Excel pivot tables, CSV cleaning, and Tableau charts match the core of this role. SQL appears only in your skills list, so show a query you wrote, and say who your findings were for."),
    ("bf4299212c275322", "af3eda9a5d6b7755", 74, 76,
     ["React", "accessibility", "CSS", "Git", "JavaScript"], ["code review"],
     "Your events site shows React, CSS, and keyboard navigation, which speaks directly to accessible interfaces. JavaScript is only listed as a skill and code review is missing; mention reviews if you gave or got any."),
    ("342eef203626b6ac", "0a86786123683d1f", 66, 68,
     ["document incidents", "suspicious activity", "networking fundamentals"], ["monitor alerts"],
     "Escalating suspicious emails, recording tickets, and building a virtual network all fit this role. Nothing shows alert monitoring; reviewing firewall logs is close, so describe what you looked for."),
    ("37a2192654d61980", "842c70720e279967", 70, 71,
     ["Java", "object-oriented", "unit tests", "debug defects"], ["Agile team"],
     "Java, object-oriented grading, and tests for your study tracker match well. The posting expects Agile teamwork, and both entries are solo or teaching work."),
    ("d3ccdbe3aa3f217e", "3cb5d86f0994dc3e", 80, 81,
     ["user research", "wireframes", "prototype flows", "communicate design decisions"], ["engineers"],
     "Interviews, Figma wireframes, and testing two navigation ideas cover this posting well. Sharing feedback with the website team is close to working with engineers; say more about that handoff if you can."),
    ("44a1e38cb674cbb8", "004fed0c8aeaad01", 62, 63,
     ["Linux services", "scripts", "containers"], ["automate deployments", "CI/CD"],
     "Shell scripts for lab machines and a Dockerized Flask app match the Linux, scripting, and container parts. Deployment automation and CI/CD are missing, and those are the center of a cloud role."),
    ("1a84aa1b96446a67", "c6424c9b7531f2e6", 70, 71,
     ["gather requirements", "document workflows", "analyze process data", "communicate"], ["technical teams"],
     "Asking staff about recurring problems, updating a process document, and a Power BI dashboard map well to this role. Show communication with a technical team, not only classmates."),
    ("ed4f40030190c2ef", "a71f981532714589", 74, 75,
     ["Android", "REST APIs", "test user flows", "fix bugs"], ["development team"],
     "Kotlin screens, a recipe API, and emulator testing are strong matches. The posting wants work with a development team, and your app reads as solo class work."),
    ("e63747fa60354f50", "334b253016572391", 82, 84,
     ["test cases", "reproduce defects", "automate checks", "report results"], [],
     "Manual test cases, Selenium checks, and failure reports with screenshots match every requirement. Two automated checks is small; more automation would strengthen it."),
    ("941e58895f7adab9", "83b7b67b482b2784", 80, 81,
     ["relational tables", "SQL", "data quality"], ["reporting requests"],
     "Designing tables, writing joins and aggregates, and checking duplicates cover the main requirements. Summarizing missing responses is close to reporting; frame it as a report if it was one."),
    ("421ae929ac7cc817", "6cf3dc686fbff6e7", 82, 83,
     ["explain software", "maintain documentation", "interview experts", "organize examples"], [],
     "Rewriting setup steps, documenting endpoints, and organizing examples by task fit this role closely. Asking contributors about confusing steps is good evidence of working with subject matter experts."),
    ("0f7a39cfb4ed3c1b", "a6b27a8ae2f55e1a", 76, 77,
     ["prepare datasets", "baseline models", "evaluate results", "explain limitations"], [],
     "Your house price project touches every requirement, including limitations. It is your only entry, so the evidence rests on one class project."),
    ("2a5990af99fd0e90", "43ede6cb35366adb", 66, 67,
     ["troubleshoot hardware", "communicate with users", "manage tickets"], ["software troubleshooting", "security procedures"],
     "Printer troubleshooting and logging incidents in a ticket system fit well. Software problems and security procedures are not shown; the equipment checklist is a procedure but not a security one."),
    ("a9cedbbda8f97785", "b1f001d38f251201", 78, 79,
     ["gameplay features", "C#", "collaborate with artists", "test player interactions"], [],
     "Player movement in C#, three levels, collision testing, and work with a classmate on art match this posting well. The counselor role adds little for this job."),
    ("b016c0521d97956b", "b69b5a994163a801", 55, 57,
     ["protect sensitive information", "write code"], ["analyze transactions", "quantitative results", "reliable code"],
     "Protecting payment information and your Python expense tool are relevant. The posting stresses transaction analysis and communicating numbers, and nothing shows either yet."),
    ("2d5c246091a76db1", "f6fbf71c3e8ddb74", 80, 81,
     ["track campaign performance", "create reports", "test content", "recommend improvements"], [],
     "Click tracking, comparing two post formats, open and click rates, and two recommendations cover this role. Google Analytics is listed but not shown in any entry."),
    ("071b41bfc6dcd64f", "2d1d7267a0359654", 76, 77,
     ["microcontrollers", "sensor data", "document experiments"], ["debug hardware interfaces"],
     "The Arduino temperature monitor matches microcontrollers and sensors, and you record results. Debugging a hardware interface is not described; say what broke and how you fixed it."),
    ("a2acd0e0c538d47b", "0bdc7badddfdbdce", 68, 69,
     ["websites", "explain technical tasks", "small team"], ["spreadsheets", "protect donor data"],
     "WordPress updates and teaching volunteers the scheduling site fit well. You updated donor records but don't say how you kept them safe, and spreadsheets are only in your skills."),
    ("6711abd640037a36", "07e111255d364d73", 52, 53,
     ["implement small features", "write tests"], ["existing codebase", "ask clear questions"],
     "Your reminder program shows small features and tests. The posting is about joining an existing codebase and team, and nothing shows that yet; training two new employees hints at clear communication."),
]


def grade(score, matched, missing, summary):
    return {"scorable": True, "score": score, "matched_keywords": matched,
            "missing_keywords": missing, "summary": summary}


replies = {}
for before, after, s_before, s_after, matched, missing, summary in CASES:
    replies[before] = grade(s_before, matched, missing, summary)
    replies[after] = grade(s_after, matched, missing, summary)
Path(__file__).with_name("alignment_round1.json").write_text(json.dumps(replies, indent=2) + "\n", encoding="utf-8")
print(len(replies))
