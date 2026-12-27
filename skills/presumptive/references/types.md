# Decision types

The scan gives each user a 4-letter type, one letter per axis:

- F fast / C careful
- A acts / K asks first
- S solo / T team
- Q quality first / B budget first

A type only pre-selects quiz answers; the user's answer wins, and live deploys always ask.

| Type | Name | In one line | level | merge after checks | preview deploy | send | spend up to | delete |
|---|---|---|---|---|---|---|---|---|
| FASQ | Solo Sprinter | Fast, decisive, wants it great. Ship it, then show me. | just-do-it | yes | yes | known | $100 | project |
| FASB | Scrappy Shipper | Fast, decisive, frugal. Done beats fancy. | just-do-it | yes | yes | known | $25 | project |
| FATQ | Captain Go | Moves the whole crew fast and expects it polished. | just-do-it | yes | yes | never | $100 | project |
| FATB | Hustle Lead | Keeps the team moving and the bill small. | just-do-it | yes | yes | never | $25 | project |
| FKSQ | Speedy Perfectionist | Wants it fast and right, so checks in on the big calls. | balanced | ask | yes | never | $100 | never |
| FKSB | Quick Checker | Fast hands, short questions, tight wallet. | balanced | ask | yes | never | $25 | never |
| FKTQ | Rally Director | Fast pace, others in the loop, high bar. | balanced | ask | yes | never | $100 | never |
| FKTB | Fast Coordinator | Quick, keeps people posted, watches spend. | balanced | ask | yes | never | $25 | never |
| CASQ | Craftsman | Trusts you to act, but measures twice. | balanced | yes | yes | known | $25 | project |
| CASB | Thrifty Builder | Acts alone, careful and cost-minded. | balanced | yes | yes | known | $0 | project |
| CATQ | Quality Lead | Lets the team act, holds a high bar with checks. | balanced | yes | yes | never | $25 | project |
| CATB | Steady Operator | Calm, checked, team-aware, on budget. | balanced | yes | yes | never | $0 | project |
| CKSQ | Careful Artisan | Wants to see it before it moves, and wants it beautiful. | ask-often | ask | ask | never | $25 | never |
| CKSB | Penny Guard | Asks first, spends last. | ask-often | ask | ask | never | $0 | never |
| CKTQ | Gatekeeper | Nothing ships without the right people seeing it. | ask-often | ask | ask | never | $25 | never |
| CKTB | Committee Treasurer | Every move and every dollar gets a look. | ask-often | ask | ask | never | $0 | never |
