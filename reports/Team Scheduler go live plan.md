# Take Team Scheduler live, legally, within one quarter

Team Scheduler can sign its first paying Egyptian client within about three months, and the work that blocks that deal is mostly legal and commercial, not engineering. Do six things first. Form a one person company (OPC). Get the Personal Data Protection Centre (PDPC) processor licence and appoint a data protection officer (DPO). Move the server off Oracle's unsupported free tier. Adopt a free standard contract set. Price below the mid-market at about **$12 per agent per month**. Sell through founder-led, paid proofs of concept to mid-tier Egyptian contact centres that still schedule in Excel. The urgency is real. Egypt's data protection regulations (Decree 816 of 2025) came into force on about **1 November 2026**. Storing an Egyptian client's employee data on a server outside Egypt, including the current Oracle Saudi region, now counts as a cross-border transfer that needs its own PDPC licence. An unlicensed transfer carries a fine of **EGP 500,000 to 5 million** and possible prison ([Consortio Law Firm](https://consortiolawfirm.com/cross-border-data-transfer-egypt-pdpl/)). On the product side, the large multinational BPOs are effectively out of reach for now. Gartner treats vendor-maintained connectors to the contact-centre telephony platform (the ACD) as a mandatory feature, and buyers' RFPs routinely eliminate vendors without SOC 2 or SSO ([Gartner Peer Insights](https://www.gartner.com/reviews/market/contact-center-workforce-management-solutions); [WFM Labs](https://wiki.wfmlabs.org/wiki/WFM_Vendor_Selection_Guide)). The open segment is small and mid-size centres replacing spreadsheets, which over 60% of contact centres still use for forecasting and scheduling ([Peopleware, 2026](https://blog.peopleware.com/wfm-strategy/7-lessons-learned-about-wfm-in-the-latest-survey)).

All figures were read on 1 December 2026 (Egypt time, UTC+2). Every fact below carries its source. Sentences that start with "Recommendation" are my advice built from those facts, not facts themselves. This is research, not legal or tax advice: an Egyptian lawyer and tax adviser must confirm each legal step before the first contract is signed.

## The action plan, in order

Work through the plan in this order. Each step unblocks the next, and none needs new engineering except the last.

| Order | Action | Why now | Cost found in sources |
|---|---|---|---|
| 1 | One-hour paid opinion from an Egyptian data-protection lawyer on hosting location and who holds the transfer licence | The hosting choice and every contract depend on it, and the sources disagree on who holds the licence | Not found |
| 2 | Register an OPC with GAFI, then get the tax card, e-invoicing and a CBE-supervised bank account | Limited liability for handling clients' HR data; the PDPC licences only a legal entity; zero-rated exports need a local bank | About EGP 50,000 paid-in capital in practice (secondary source); GAFI fees not found |
| 3 | Upgrade the Oracle account to Pay As You Go and set up encrypted off-site backups | Ends the no-SLA, reclaimable free tier at almost no cost | US$0–27 a month plus US$0 for backups |
| 4 | Ask Orange Egypt Business and Raya for an in-Egypt server quote | Hosting in Egypt avoids the transfer licence for Egyptian clients | Quote only |
| 5 | Apply to the PDPC for a processor licence, register a DPO and request approval for sick-status data | In force since about 1 November 2026 | No fee up to 100,000 records |
| 6 | Adopt Common Paper's agreement, DPA and SLA; write a privacy policy, a security annex and pilot terms | Needed to sign the first pilot | Free (CC BY 4.0) plus lawyer review |
| 7 | Publish prices and a paid four-week proof-of-concept offer | Buyers expect a 2–4 week POC on their own data | — |
| 8 | Founder outreach to 30 mid-tier Egyptian centres; apply to TIEC's Start IT program; free G2 and Capterra profiles | Cheapest way to win the first three references | Start IT offers up to EGP 480,000 in support |
| 9 | After the first paid client: SSO, then one ACD connector chosen by that client, then a SOC 2 or ISO 27001 readiness plan | These are the gaps that block the mid-market and the Gulf | Not costed |

The sections below give the evidence for each step.

## Upgrade the Oracle box first; host Egyptian data in Egypt if the quote fits

### What the sources say

The current server breaks two rules for paid production. First, Oracle's free tier has **no SLA**, and customers using only Always Free resources "are not eligible for Oracle Support" ([Oracle Free Tier FAQ](https://www.oracle.com/cloud/free/faq/)). Second, Oracle can reclaim an Always Free instance it judges idle: one whose 95th-percentile CPU, network and memory use all stay below 20% over seven days ([OCI docs](https://docs.oracle.com/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)). A CP-SAT solver that runs for 5–30 minutes and then sits idle can trip that test in a quiet week. Oracle also says that upgrading to Pay As You Go keeps the free allowance: "Oracle doesn't charge for Always Free resources after you upgrade" ([OCI docs](https://docs.oracle.com/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)).

On cost, Oracle's sources disagree. The global price list gives Pay As You Go accounts **3,000 free A1 OCPU-hours and 18,000 free GB-hours a month**, then US$0.01 per OCPU-hour and US$0.0015 per GB-hour ([Oracle price API B93297](https://apexapps.oracle.com/pls/apex/cetools/api/v1/products/?partNumber=B93297&currencyCode=USD); [B93298](https://apexapps.oracle.com/pls/apex/cetools/api/v1/products/?partNumber=B93298&currencyCode=USD)). Oracle's Middle East price list repeats the same 3,000 / 18,000 allowance for A1 Flex on Pay As You Go, and lists Jeddah, Riyadh, Abu Dhabi and Dubai ([Oracle Middle East price list](https://www.oracle.com/middleeast/cloud/price-list/)). The docs say the allowance equals 2 OCPU and 12 GB, half of that. On list prices, the current 4 OCPU / 24 GB shape therefore costs **US$0 a month** on the price list's allowance, **about US$27** on the docs' allowance, or **US$55.48** with no allowance at all. Those numbers are my arithmetic on Oracle's list prices; I found no published SLA percentage for paid Oracle compute.

Official provider pages give these list prices for a 4 vCPU server, and these contractual SLAs. Prices are as published, with no currency conversion.

| Provider and plan | vCPU / RAM | Price a month | Contractual SLA |
|---|---|---|---|
| Contabo Cloud VPS 4 (shared) | 4 / 8 GB | **$5.28** on a 24-month term, VAT included; region not found ([Contabo](https://contabo.com/en/pricing/)) | 99.9% yearly connectivity, in its terms ([Contabo T&Cs](https://contabo.com/en/legal/terms-and-conditions/)) |
| OVHcloud VPS-2 / VPS-3 (shared) | 4 / 8 GB; 6 / 12 GB | from **$8.50**; from $12.32 ([OVHcloud](https://us.ovhcloud.com/vps/)) | 99.9% ([OVHcloud SLA](https://us.ovhcloud.com/legal/sla/vps/)) |
| Hetzner CX43 / CAX31 (shared, "currently unavailable") | 8 / 16 GB | €16.49 / €21.49, excluding VAT ([Hetzner Cost-Optimized](https://www.hetzner.com/cloud/cost-optimized/)) | 99.9% monthly ([Hetzner terms](https://www.hetzner.com/legal/cloud-server/)) |
| Akamai/Linode Shared 8 GB | not stated / 8 GB | $40 ([Linode](https://www.linode.com/pricing/)) | 99.99% ([Akamai SLA](https://www.akamai.com/legal/sla-compute)) |
| Akamai/Linode Dedicated | 4 dedicated / 8 GB | **$72** ([Linode](https://www.linode.com/pricing/)) | 99.99% |
| Hetzner CCX23 (dedicated) | 4 dedicated / 16 GB | **€73.49** Helsinki, €86.49 Nuremberg, excluding VAT ([Hetzner General Purpose](https://www.hetzner.com/cloud/general-purpose/)) | 99.9% monthly |
| DigitalOcean CPU-Optimized | 4 dedicated / 8 GB | $84 ([DigitalOcean](https://www.digitalocean.com/pricing/droplets)) | 99.99% ([DigitalOcean SLA](https://www.digitalocean.com/sla/cpu-droplets)) |
| AWS Lightsail | 4 / 16 GB or 4 / 8 GB | $84; Bahrain and UAE availability not found ([AWS Lightsail](https://aws.amazon.com/lightsail/pricing/)) | EC2: 99.5% for a single instance ([AWS EC2 SLA](https://aws.amazon.com/ec2/sla/)) |
| Azure D4ps_v5 / D4as_v5 Linux | 4 / 16 GiB | $112.42 / $125.56 in the page's default region; UAE and Qatar prices not found ([Azure](https://azure.microsoft.com/en-us/pricing/details/virtual-machines/linux/)) | not captured |

Hetzner raised prices from 1 April 2026 ([Hetzner statement](https://www.hetzner.com/pressroom/statement-price-adjustment/)). Hetzner says its shared plans are for "low to medium CPU usage" and its dedicated plans for "constantly high CPU usage" ([Hetzner](https://www.hetzner.com/cloud/pricing)), which matters for a solver that keeps several cores busy for up to 30 minutes.

Off-site backups can cost nothing. Cloudflare R2 ($0.015 per GB-month, free egress), Backblaze B2 ($6.95 per TB-month) and Oracle Object Storage each give the first 10 GB free. Hetzner's 1 TB Storage Box costs €3.20 a month, and its Object Storage costs €6.49 a month including 1 TB, both excluding VAT ([Cloudflare R2](https://developers.cloudflare.com/r2/pricing/); [Backblaze](https://www.backblaze.com/cloud-storage/pricing); [Hetzner Storage Box](https://www.hetzner.com/storage/storage-box/); [Hetzner Object Storage](https://www.hetzner.com/storage/object-storage/)).

Data protection decides where the server can be. Egypt's Law 151 of 2020 defines storing personal data abroad as a cross-border transfer. That needs its own PDPC licence or permit naming each destination country, and the destination must protect data at least as well as Egypt does ([Consortio](https://consortiolawfirm.com/cross-border-data-transfer-egypt-pdpl/); [ICLG](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)). The PDPC guideline says foreign cloud hosting needs this supplementary approval ([PDPC Licenses and Permits, archived](https://web.archive.org/web/20260205103005id_/https://pdpc.gov.eg/assets/pdf-data/Guidelines/Licenses%20and%20Permits.pdf)), and **no adequacy list had been published** ([Raversys](https://raversys.co.uk/resources/egypt-pdpl-executive-regulations-architecture)). No hyperscaler region exists in Egypt. Orange Egypt Business sells VPS hosting from Cairo and Alexandria data centres but publishes no prices ([Orange Egypt](https://www.orange.eg/en/business/business-solutions/hosting-and-data-center)), and HOSTKEY lists Cairo as "available soon" ([HOSTKEY](https://hostkey.com/vps/middle-east/)).

The Gulf points the other way. Saudi banks and other SAMA-regulated firms need SAMA approval to use cloud services outside the Kingdom ([Aziz Al Khunizan](https://azizme.com/en/ksa-hosting-compliance)). Saudi and UAE law allow transfers abroad under conditions such as adequacy or contractual safeguards ([BD Emerson](https://www.bdemerson.com/article/saudi-pdpl); [Crosstride](https://www.crosstride.com/blog/uae-pdpl-vs-saudi-pdpl/)). For Saudi buyers, the existing Oracle Saudi region is therefore an asset.

### Recommendation

Upgrade the existing Oracle account to Pay As You Go this week. It is the same box at **US$0–27 a month**, it gains support and stops idle reclamation, and a budget alert caps any surprise. Then check the console to see which allowance applies.

Add nightly encrypted Restic or Borg backups to R2 or B2 in another provider (**US$0**). Encrypting on the client keeps sick-status data unreadable at the storage provider.

For the first Egyptian client, host in Egypt if the Orange Egypt or Raya quote fits within the contract value. That removes the transfer licence entirely. If it does not, stay on Oracle Saudi and name Saudi Arabia in a transfer licence. One caution: a backup stored abroad is also a transfer, so name its country in the licence too.

Keep Oracle Jeddah or Riyadh as the default for Gulf clients. Use a Hetzner CCX23 in Helsinki (**€76.69 a month** with a Storage Box) for clients outside both regions, or as a fallback if Arm performance or Oracle capacity becomes a problem. Benchmark a real solver run on the shared and dedicated plans before choosing.

In contracts, promise **99.5% monthly uptime, excluding announced maintenance**. That is my reasoned figure, not a sourced standard: a single server cannot honestly promise more than its host's 99.9%.

Do not pick Contabo or OVHcloud on price alone. At $5.28 and $8.50 they are far cheaper than Hetzner on paper, but they share CPU, so they qualify only if a real solver run passes the benchmark above. Linode Dedicated ($72, 99.99% SLA) is the closest alternative to Hetzner CCX23 if Hetzner stock or terms become a problem.

Not found: Google Cloud Doha/Dammam and AWS EC2 Bahrain/UAE prices, Vultr's 4-vCPU price, and a compute SLA percentage for paid Oracle; latency from Cairo to any region; Hetzner VAT treatment for Egyptian buyers; domain and email costs.

## Price at $12 per agent, well below the $25 mid-market

### What the sources say

Few contact-centre WFM vendors publish prices, and the ones that do fall into three bands. At the low end, general shift tools cost **$1.70–$9 per user per month** (Sling, When I Work, Deputy). Soon, a small WFM tool with Erlang forecasting, costs **$4 / $8 / $16** on annual billing ([Rewordin](https://www.rewordin.com/blog/best-employee-scheduling-software); [Soon.works](https://soon.works/compare/best-contact-center-workforce-management-software)).

The middle band runs from **$25 to $45**. Assembled charges $25 Core, $45 Pro and $75 Enterprise per agent, plus an unpublished platform fee ([Assembled](https://www.assembled.com/pricing); [Lorikeet](https://www.lorikeetcx.ai/articles/workforce-management-software-support-teams-2026)). Zendesk's WFM add-on costs about $25 ([Intercom](https://www.intercom.com/learning-center/zendesk-pricing)).

The top band is Genesys's WEM add-on at **$40–$95** depending on source and licence type, and full suites that include WFM at **$155–$249** (Genesys CX 3, NICE CXone Mpower) ([Ender Turing](https://enderturing.com/blog/genesys-pricing); [Genesys help](https://help.mypurecloud.com/articles/add-workforce-engagement-management-to-your-subscription/); [Genesys pricing](https://www.genesys.com/pricing)). Verint, Calabrio, Peopleware, Playvox and NICE IEX quote only.

On pricing models, per named agent per month billed annually is the norm. Annual-prepay discounts run 10–20% (Deputy 10%, Sling 15%, Connecteam 18%, Soon 20%) ([Rewordin](https://www.rewordin.com/blog/best-employee-scheduling-software)). The only contact-centre WFM example of a base fee plus per-agent overage is injixo's €299 a month for 15 users plus €9 for each extra user ([OMR](https://omr.com/en/reviews/product/injixo); the year is not stated). **No vendor publishes volume bands** such as 1–50 or 51–200 agents, so any bands Team Scheduler sets are a design choice, not a market fact.

Egyptian context sets the ceiling and shows the value. The Central Bank of Egypt (CBE) rate was **EGP 54.77 buy / 54.91 sell per dollar** on 26 November 2026, with the pound down about 15% in a year ([Starta Markets, citing CBE](https://startamarkets.com/currencies/usd)). A fully loaded outsourced agent in Egypt costs about **$12 an hour, or about $1,920 a month** ([RethinkCX](https://www.rethinkcx.com/resources/bpo-cost-index/egypt)). A Concentrix team leader in Cairo earns an estimated **EGP 15,000–31,000 a month** ([Glassdoor](https://www.glassdoor.com/Salary/Concentrix-Team-Leader-Cairo-Salaries-EJI_IE31549.0,10_KO11,22_IL.23,28_IM1175.htm)). NICE claims its WFM cuts operating costs by 10–15% a year, which is a vendor claim ([NICE IEX](https://www.nice.com/products/workforce-management/nice-iex-wfm)). Assembled's founders said that usage pricing with no minimum left them with **eight months without revenue**, because customers cut their usage to zero instead of leaving ([SaaS Club](https://saasclub.io/podcast/assembled-ryan-wang-460/)).

### Recommendation

Charging Assembled's $25 is hard to justify yet. Team Scheduler lacks the ACD connectors, SSO and certification that the $25–45 band includes. Charging at Deputy level undersells a tool with Erlang staffing, a solver and capacity planning. Pitch it at the top of the small-WFM band, priced in dollars:

| Plan | Price (recommendation) | What it includes | Basis in the facts |
|---|---|---|---|
| Standard, per agent | **$12 per agent per month billed annually; $15 billed monthly** | Forecasting, Erlang staffing, solver scheduling, validation, leave and swaps, RTA board, Excel in and out | Top of Soon's $4–16 band, half of Assembled Core's $25; the 20% annual discount matches Soon |
| Minimum | **20 agents ($240 a month)** | Applies to every plan | Avoids Assembled's no-minimum trap; same idea as injixo's 15-user base |
| Bulk site licence, 100 agents | **$11,500 a year (about $9.60 per agent)**, paid annually | Same features, fixed seat block, 10% overage allowance | Design choice: about 20% off list for a prepaid commitment |
| Bulk site licence, 250 agents | **$24,000 a year ($8 per agent)** | As above | Design choice |
| Paid proof of concept | **$500 for four weeks, credited against the first year** | Import their history, back-test forecasts, generate and validate schedules | POC norms of 2–4 weeks on the buyer's data ([WFM Labs](https://wiki.wfmlabs.org/wiki/WFM_Vendor_Selection_Guide)) |
| Plus tier (later) | **$20–25 per agent** once SSO and an ACD connector ship | Adds integrations and SSO | Matches the $25 entry point of the middle band |

Invoice Egyptian clients in EGP at the CBE sell rate on the invoice date, with the dollar list price as the reference. A fixed EGP list price would lose about 15% a year at the past year's rate of depreciation.

For scale: at about EGP 55 to the dollar, the 20-agent minimum is about **EGP 13,200 a month**, less than one team leader's monthly pay. At $12, the licence is about **0.6%** of a $1,920 agent-month, against a vendor-claimed saving of 10–15% of operating cost.

Waive the POC fee for at most the first two clients, and only in exchange for a written, named case study.

Not found: how much Egyptian or Gulf buyers pay per agent for WFM today, regional rate cards from the big vendors, and any local WFM competitor.

## Win the first three clients by direct outreach, not ads

### What the sources say

The Egyptian market is concentrated, and its biggest firms are hard to reach. ITIDA counts **252 offshoring companies with 282 delivery centres** and more than 195,000 staff. 177 of the companies are multinationals. TP employs about 26,800 people in Egypt, Concentrix 24,500, _VOIS 9,500 and Sutherland more than 6,000 ([ITIDA, Aug 2026](https://itida.gov.eg/english/PressReleases/Pages/egypt-pm-madbouly-mcit-minister-raafat-hindy-alexandria-visit.aspx)). Raya Contact Center had an estimated 4,008 staff ([Revelio Labs](https://www.reveliolabs.com/companies/raya-contact-center/employees)).

Assembled's path is the best documented one. Its first customers came through friends and introductions. It focused on teams of 20 to 200 agents, grew through happy customers vouching for it in community threads, and hired go-to-market staff only after passing $1M ARR ([SaaS Club](https://saasclub.io/podcast/assembled-ryan-wang-460/); [WFM Labs](https://wiki.wfmlabs.org/wiki/Assembled)).

Paid search is expensive for this category. Worldwide, Google lists **$35.86 per click** for "workforce management software", **$18.06** for "call center workforce management software" and **$178.24** for "call center scheduling software", which gets only 390 searches a month (DataForSEO through Firecrawl; no public URL). LinkedIn B2B clicks average **$9.39** ([Digital Applied](https://www.digitalapplied.com/blog/linkedin-ads-benchmarks-2026-cpc-ctr-cvr-industry)). Thought-leader ads average **$2.29** ([CR8](https://cr8.eco/linkedin-ads-benchmarks)), and one aggregator puts Middle East clicks at $4.50–7.00 ([Benly](https://benly.ai/learn/linkedin-ads/linkedin-ads-cost)).

Software directories cost little to join. G2 and Capterra profiles are free. G2's Starter plan costs $299 a month, and Capterra pay-per-click needs about a $500 monthly minimum ([Blastra](https://blastra.io/blog/g2-capterra-vendor-pricing-compared/); [RightHello](https://righthello.com/capterra-ppc/)).

TIEC's Start IT program gives early-stage ICT startups up to **EGP 480,000** in grants and in-kind services, plus **$10,000 in AWS credits** ([TIEC](https://tiec.gov.eg/English/MediaCenter/PressReleases/Pages/start-it-47-cohort-digital-perks-2025.aspx)).

Several events reach these buyers:

- ITIDA's Global Offshoring Summit (Cairo, November) gathers Egyptian BPO leadership ([SIS](https://sis.gov.eg/en/media-center/events/the-global-offshoring-summit-2025/)).
- GITEX Global runs 7–11 December 2026 in Dubai, and LEAP runs 12–15 April 2027 in Riyadh ([CX Today](https://cxtoday.com/the-essential-2026-conference-calendar-for-contact-center-and-cx-leaders); [LEAP](https://onegiantleap.com/)).
- The SWPP conference is "designed specifically for workforce management professionals in the contact center" ([SWPP](https://swpp.org/event/2026-swpp-annual-conference/)).

Booth prices for all of them were not found.

### Recommendation

The first channel is founder-led direct outreach. Contact the WFM leads and operations heads at about 30 mid-tier Egyptian BPOs and in-house centres (banks, telcos and e-commerce firms with 20–500 agents), and lead with the paid four-week POC. Skip the multinationals' global procurement. Approach their site WFM teams only for a side use such as capacity planning or schedule validation for one programme.

Apply to Start IT once the company exists. The AWS credits do not cover the Oracle server, but the cash support does. Create free G2 and Capterra profiles now, so the first reviews have somewhere to land.

Spend nothing on Google Ads. At $18–36 a click, $500 a month buys only about 15–30 clicks. Instead, put **about $300 a month** into LinkedIn thought-leader posts from the founder's own profile, targeting WFM and operations titles in Egypt and the Gulf. At the $2.29 benchmark that is roughly 130 clicks a month.

Attend the Cairo summit and apply to the startup zones at GITEX and LEAP rather than buying booths. Treat SWPP as a 2027 option for international reach. Do not buy a G2 plan until at least five client reviews exist.

Not found: Egyptian Google or LinkedIn click prices, CCaaS app-store and reseller terms, and the names of WFM heads at target companies.

## Sign five documents and four registrations before the first invoice

### What the sources say

**Company.** An OPC gives limited liability on a single founder. The law sets a nominal minimum capital of EGP 1,000, but one secondary source says GAFI "typically requires" about EGP 50,000 paid in ([Bylawme](https://www.bylawme.com/post/types-of-companies-egypt-legal-structures-registration-foreign-ownership)). GAFI steps take roughly 1–3 days for the name, 1–7 days for the capital certificate and 3–10 business days for filing ([Global Law Experts](https://globallawexperts.com/news/company-formation-egypt-2)). A temporary tax card valid for eight months is available during setup, but it cannot issue e-invoices ([PwC, 2026](https://www.pwc.com/m1/en/tax/documents/2026/egypt-second-tax-facilitation-package.pdf)).

**Tax.** VAT is **14%**, and registration is required at **EGP 500,000** of turnover over 12 months ([PwC Tax Summaries](https://taxsummaries.pwc.com/egypt/corporate/other-taxes); [Legal Invest](https://legalinvestco.com/en/faq/mt-tltzm-alshrkat-baltsgyl-fy-mnthom-dryb-alkym-almdaf-vat-fy-msr)). Exported services can be zero-rated with three documents: a contract with the non-resident client, an e-invoice that shows the service and its value separately from VAT, and proof of payment by bank transfer to a CBE-supervised bank ([EY](https://www.ey.com/en_gl/technical/tax-alerts/egypt-advances-vat-reform-by-canceling-vat-on-certain-exported-services)). The instruction does not mention software.

The simplified regime under Law 6 of 2025 taxes turnover at **0.4% to 1.5%** for businesses up to EGP 20 million. It excludes professional consulting firms that earn 90% or more of their turnover from one or two clients, and opting in locks the business in for five years ([Wealth Advisory Egypt](https://wealth-eg.com/law-no-6-of-2025-egypt-simplified-tax-regime-for-smes/)).

Stripe does not support Egyptian entities. Payoneer does ([agentaos](https://agentaos.ai/countries/egypt); [StartGlobal](https://startglobal.co/us/international/egypt/payoneer/)).

**Data protection.** Every legal entity acting as a controller or processor must have a DPO. Failing to appoint one carries a fine of EGP 200,000 to 2 million. A licence for both roles costs nothing up to 100,000 records, and a single-role licence costs half. Health data, which includes sick status, is sensitive and needs prior PDPC approval. Breaches must be reported to the PDPC within **72 hours** ([ICLG](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)). The employer is the controller of its employees' data, and consent is often the wrong lawful basis because of the power imbalance (ICLG).

The sources leave one important point open: whether the client, the vendor or both must hold the cross-border transfer licence.

**Contracts and IP.** Common Paper's Cloud Service Agreement v3.0 is free under CC BY 4.0 and has a matching DPA and optional SLA ([Common Paper](https://commonpaper.com/standards/cloud-service-agreement/)). Bonterms is an equivalent alternative ([Bonterms](https://bonterms.com/standard/bonterms-cloud-terms-v1)). GDPR Article 28(3) lists the eight duties a processor contract must impose ([EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)). Egypt has recognised e-signatures since Law 15 of 2004 ([WIPO Lex](https://www.wipo.int/wipolex/en/legislation/details/13546)). Copyright is automatic, and software can be deposited with ITIDA. Trademark filing costs EGP 3,500–5,500 per class according to one 2026 vendor ([Legacy Partners](https://legacypartners.global/country/trademark-registration-egypt/)); the statutory caps differ, so check with the Trademark Office.

### Recommendation

Register an OPC, not a sole proprietorship. Do not opt into Law 6 until a tax adviser confirms that a one- or two-client SaaS business will not be classed as excluded consulting. Have Gulf clients pay by bank transfer to the OPC's Egyptian account, so the zero-rating evidence is clean.

Name a DPO; the founder can hold the role at the start, if the lawyer agrees. Then apply for a processor licence. Store sick status as "absent – sick" with no medical detail. Deposit the source code with ITIDA, and ask the lawyer whether "Team Scheduler" is too descriptive to register in classes 42 and 9.

The document set, and what each document must contain:

| Document | Must include |
|---|---|
| Cloud service agreement (Common Paper v3.0) | Per-agent access licence and restrictions; fees, late payment, renewal price notice; term and auto-renewal; termination; data export window then deletion; IP stays with the provider, data with the client; confidentiality; limited warranties; liability cap with carve-outs; governing law (Egyptian courts or CRCICA; DIFC or ADGM for Gulf clients) |
| Order form | Parties, plan, seats, price and currency, VAT treatment (14% or zero-rated export), start date and term, payment method, which DPA and SLA apply |
| SLA | 99.5% monthly uptime excluding announced maintenance, how it is measured, service credits as the sole remedy, support hours and response times by severity |
| DPA | GDPR Art. 28(3) items: documented instructions, staff confidentiality, security, sub-processors (Oracle, backup provider), help with data-subject rights, deletion or return at the end, audits. Egyptian PDPL additions: breach notice to the client fast enough for its 72-hour deadline, hosting and backup countries, the transfer licence, sensitive-data handling |
| Pilot terms | No warranty or SLA, fixed end date, data deleted at the end, fee credited against year one (as in Bonterms' trials term) |
| Also needed | Privacy policy for the vendor's own data, acceptable use policy, a security annex (encryption, access control, backups, logging, incident response), a mutual NDA |

The 12-months-of-fees liability cap is common practice, but no source was fetched to confirm it. Also not found: GAFI fees, PDPC application procedure and timing, transfer-licence fees, withholding tax on Egyptian B2B payments, ITIDA software-exporter benefits, and insurance options.

## Sell the solver and speed now; build SSO and connectors after the first client

### What the sources say

Buyers have real pain. Absence and lateness is the top scheduling problem for 40% of centres, followed by volume volatility ([Peopleware](https://blog.peopleware.com/wfm-strategy/7-lessons-learned-about-wfm-in-the-latest-survey)). In a Verint survey, 31% of agents planned to leave within six months, and nine in ten called schedule flexibility important ([Verint, 2026](https://www.verint.com/press-room/2026-press-releases/nearly-one-third-of-contact-center-agents-plan-to-quit-as-agent-experience-falls-short/)). G2 reviewers of NICE complain about slow schedule generation, more than a week of training, a dated interface, and a tool that "will allow you to schedule conflicts without giving errors" ([G2](https://www.g2.com/products/nice-workforce-management/reviews?qs=pros-and-cons)).

Buyers also have hard filters. Gartner's mandatory features include vendor-maintained ACD connectors, real-time monitoring and omnichannel scheduling ([Gartner](https://www.gartner.com/reviews/market/contact-center-workforce-management-solutions)). Practitioner guides eliminate vendors with no ACD integration path, no SOC 2, GDPR compliance or data residency, or "startup risk". IT departments ask for SSO, and agents ask for mobile access ([WFM Labs](https://wiki.wfmlabs.org/wiki/WFM_Vendor_Selection_Guide)).

### Recommendation

The selling points are the solver with independent schedule validation, which answers both the RFP question about optimisation method and the NICE complaint about schedule conflicts. Add to that the Excel import and export that replaces the spreadsheet, forecast back-tests with Erlang for voice, chat and email, agent preferences and swaps as a retention lever, deployment in weeks rather than months, and local support with EGP invoicing. The features come from the product brief; the buyer evidence above is sourced.

Before selling, build three things:

- **A POC kit:** import the buyer's data, back-test against their current method, and produce a validated schedule report.
- **A short security pack:** hosting country, encryption, access control, backups, and data export at exit. It stands in for certification at the start.
- **One case study with before-and-after numbers.**

The gaps that block sales, in the order to close them:

1. **SSO.** IT departments ask for it, and it is cheap to build.
2. **One ACD connector.** Build for whichever platform the first paying client uses (Genesys, NICE CXone, Amazon Connect or Five9); no source shows which one leads in Egypt. It also turns the RTA board from manual entry into live agent states.
3. **A SOC 2 or ISO 27001 readiness plan.**
4. **Mobile access.**
5. **Arabic UI.** No source measured demand for an Arabic interface, so let clients pull it rather than building it speculatively.

Saudi regulated sectors require in-Kingdom hosting, which the Oracle Saudi region already provides.

## Conclusion

The cheapest risks to remove are also the ones that could hurt most. The free server can be reclaimed without warning, and an unlicensed data transfer carries a fine of up to EGP 5 million. Fixing both costs less than US$30 a month and one lawyer's opinion. The real strategic choice is where Egyptian data lives. Hosting in Egypt makes every Egyptian deal simpler, while the existing Saudi region is what Gulf buyers will insist on. That argues for running two small deployments rather than one global one.

Price is not the obstacle. At $12 an agent, Team Scheduler costs about half of the cheapest mid-market tool and well under 1% of an agent's monthly cost. What stands between it and the larger deals is evidence: a named case study, a security pack, SSO and one live connector. The first three clients should be chosen as much for the proof they can provide as for the revenue they bring.
