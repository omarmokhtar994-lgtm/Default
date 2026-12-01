# Legal, tax and contract checklist for selling Team Scheduler (B2B SaaS) from Egypt

Research notes, 2026-12-01 (Egypt time, UTC+2). This is research, not legal advice. An Egyptian lawyer and tax adviser must confirm every step before it is relied on. Sixteen tool calls were used, so some topics stay thin and are listed under Gaps. Every figure below has its source next to it. Anything not confirmed is marked "not found".

Two corrections to the brief:
- The simplified tax regime for small businesses is **Law No. 6 of 2025**, not Law 6 of 2023.
- The Egyptian PDPL executive regulations are **Minister of Communications and IT Decree No. 816 of 2025**. Their compliance grace period ends **31 October 2026** (ICLG) or **1 November 2026** (Soliman, Hashish & Partners). Either way, that date has **already passed**. Licensing applies now.

## Company and tax setup in Egypt

### Takeaway
The founder can register as a sole proprietor or as a One Person Company (OPC) through GAFI. The OPC gives limited liability. Its legal minimum capital is low, but in practice GAFI expects about EGP 50,000 paid in, according to one secondary source. Registration takes days. Egyptian VAT is 14%, with registration required once turnover reaches EGP 500,000. Exported services can be zero-rated if the documents are in order. Law 6 of 2025 offers turnover tax of 0.4% to 1.5% up to EGP 20m. One trap matters here: consultancy-type businesses with 90% or more of turnover from one or two clients are excluded. Stripe is not available to Egyptian entities. Payoneer is.

### Cited Findings
**Company forms**
- Sole proprietorship: governed by commercial law, not the Companies Law. A stated minimum capital of EGP 100,000 applies for registration. It registers with GAFI (Commercial Register) and gets a tax card, often within 1 business day. The source is a secondary blog; a lawyer must confirm the EGP 100,000 figure. — [Bylawme](https://www.bylawme.com/post/types-of-companies-egypt-legal-structures-registration-foreign-ownership)
- One Person Company (introduced 2018): has a single founder, and liability is limited to the company's capital. The Companies Law sets a nominal minimum of EGP 1,000, but "GAFI typically requires that the full capital (often EGP 50,000) be paid in at incorporation." — [Bylawme](https://www.bylawme.com/post/types-of-companies-egypt-legal-structures-registration-foreign-ownership). Another secondary source says "no minimum share capital imposed, in practice EGP 50,000 is the most recommended." — [Bridgewest](https://bridgewest.eu/company-formation-in-egypt/)
- LLC: nominal capital is low (typically EGP 1,000), and each share must be at least EGP 10. — [Bylawme](https://www.bylawme.com/post/types-of-companies-egypt-legal-structures-registration-foreign-ownership)
- Joint stock company (JSC): minimum issued capital is EGP 250,000. 10% is paid at incorporation, rising to 25% within 3 months, with the rest paid within 5 years. — [PwC Doing Business in Egypt 2025](https://www.pwc.com/m1/en/tax/documents/doing-business-guides/dbie.pdf)
- Typical GAFI steps and timings: name reservation 1–3 days; capital deposit and bank certificate 1–7 days; filing the incorporation papers with GAFI 3–10 business days. — [Global Law Experts, 2026](https://globallawexperts.com/news/company-formation-egypt-2)
- After GAFI approval, the founder receives the commercial registration certificate, the tax card, and a VAT registration if needed. — [Bylawme](https://www.bylawme.com/post/types-of-companies-egypt-legal-structures-registration-foreign-ownership)
- A temporary tax card, valid for 8 months, can be issued while incorporation and licensing are completed. It cannot be used to issue e-invoices or e-receipts. This comes from the 2026 second tax facilitation package (Laws 148–155 of 2026, effective 29 July and 3 August 2026). — [PwC, 2026](https://www.pwc.com/m1/en/tax/documents/2026/egypt-second-tax-facilitation-package.pdf)

**VAT**
- The standard VAT rate is 14% under VAT Law No. 67 of 2016, effective 1 July 2017. "Exported goods and services are subject to VAT at 0% rate, provided that certain conditions are fulfilled." The supporting documents include e-invoice(s) with detailed data on the service. — [PwC Tax Summaries](https://taxsummaries.pwc.com/egypt/corporate/other-taxes)
- VAT Law Article 3 sets a zero rate for exported services. — [PwC 2019 alert](https://www.pwc.com/m1/en/tax/documents/2019/egypt-exported-services-new%20guidance-issued-egyptian-tax-authority.pdf) (older than 2025)
- ETA Instruction No. 78 of 17 November 2024 revoked the 2019 Circulars 5 and 6, which had taxed some exported services according to where the beneficiary was located. Three documents support the zero rate: (1) the contract with the non-resident recipient showing the nature of the service; (2) a tax invoice that describes the service and shows its value separately from VAT; (3) proof of payment by bank transfer to a local bank supervised by the Central Bank of Egypt. The instruction lists marketing, warranty and agency services; it does not mention software or IT services. — [EY](https://www.ey.com/en_gl/technical/tax-alerts/egypt-advances-vat-reform-by-canceling-vat-on-certain-exported-services) (dated Dec 2024, older than 2025)
- Registration threshold: EGP 500,000 over 12 months. — [Legal Invest](https://legalinvestco.com/en/faq/mt-tltzm-alshrkat-baltsgyl-fy-mnthom-dryb-alkym-almdaf-vat-fy-msr); [Sentribooks](https://sentribooks.com/tax/egypt). The ETA's e-commerce unit cites EGP 500,000 for non-resident digital services. — [ETA E-Commerce Tax Unit, LinkedIn](https://www.linkedin.com/posts/e-commerce-tax-unit-at-the-egyptian-tax-authority_nonresident-egypt-vat-activity-7420533716051206146-uRaH)

**Simplified regime (Law 6 of 2025)**
- Effective 1 March 2025. It applies to businesses with annual turnover up to EGP 20m, whether or not they are already registered. — [EY Tax News](https://taxnews.ey.com/news/2025-0577-egypt-introduces-tax-incentives-and-benefits-for-small-enterprises); [Legal 500](https://www.legal500.com/intelligence/egypt/tax/new-tax-incentives-in-law-no-6-of-2025-for-small-businesses)
- Rates are charged on turnover:

  | Annual turnover | Rate |
  |---|---|
  | Below EGP 500k | 0.4% |
  | EGP 500k to below 2m | 0.5% |
  | EGP 2m to below 3m | 0.75% |
  | EGP 3m to below 10m | 1% |
  | EGP 10m to 20m | 1.5% |

  — [Wealth Advisory Egypt](https://wealth-eg.com/law-no-6-of-2025-egypt-simplified-tax-regime-for-smes/)
- Exclusions: professional consulting where 90% or more of annual turnover comes from one or two clients, and artificially split businesses. VAT returns are filed quarterly. Once the business opts in, it cannot withdraw for 5 years. It must still use the ETA e-invoice / e-receipt systems. — [Wealth Advisory Egypt](https://wealth-eg.com/law-no-6-of-2025-egypt-simplified-tax-regime-for-smes/)
- The 2026 package (Laws 148–155 of 2026) adds a turnover-based settlement for older periods (2023 to Feb 2025, turnover up to EGP 10m) and a VAT refund period of more than 3 months for taxpayers up to EGP 20m. — [PwC, 2026](https://www.pwc.com/m1/en/tax/documents/2026/egypt-second-tax-facilitation-package.pdf)

**Receiving foreign payments**
- Stripe does not list Egypt ("Payments not supported yet"). Founders use a company in a Stripe-supported country, such as a US LLC. — [agentaos, Nov 2026](https://agentaos.ai/countries/egypt); [Eazybizee, Oct 2026](https://eazybizee.com/payoneer-egypt/)
- Payoneer is available in Egypt to receive USD and withdraw to local banks. — [StartGlobal](https://startglobal.co/us/international/egypt/payoneer/)
- Wise: Egyptian users can register and send money, but Egypt is not on the list for holding a balance. — [agentaos](https://agentaos.ai/countries/egypt)
- These payment sources are commercial vendor pages, not primary sources. Check each provider's own country page.

### Inferences
- An OPC is the natural vehicle for limited liability when handling clients' HR data. A sole proprietorship leaves the founder personally liable.
- For zero-rated export invoices, the client should pay by bank transfer to an Egyptian bank account (Instruction 78). Payoneer or a foreign-entity route may not produce the evidence ETA expects. A tax adviser must confirm this.
- Law 6 of 2025: a SaaS business with one or two early clients could fall under the 90% "consulting" exclusion if the ETA classes it as consulting. A tax adviser must confirm.
- A foreign entity such as a US LLC (Stripe Atlas) for card payments creates a second tax and compliance layer. It also does not remove the Egyptian PDPL obligations of an Egypt-based processor.

### Gaps
- Official GAFI fee schedule for an OPC or sole proprietorship: not found.
- Whether ETA treats SaaS sold to Gulf clients as a zero-rated exported service: not confirmed. Instruction 78 does not mention software.
- E-invoicing onboarding steps and timeline for a new B2B taxpayer: not researched (call budget).
- Withholding tax on B2B payments by Egyptian clients (the advance-payment system): not found in this session.
- ITIDA software-exporter registration and its benefits: not found in this session.

## Data protection (Egypt PDPL 151/2020 and abroad)

### Takeaway
Egypt's PDPL now applies in full. Decree 816 of 2025 sets the executive regulations, and the grace period ended around 31 October / 1 November 2026. A legal entity acting as a processor needs a PDPC licence or permit and a DPO. Processing sensitive data, which includes health data such as sick status, needs prior PDPC approval. Transfers abroad need a licence or permit naming the destination countries. That matters because Team Scheduler is hosted in Oracle Cloud's Saudi region. Breaches must be notified to the PDPC within 72 hours.

### Cited Findings
**Egypt**
- The PDPL and Decree No. 816 of 2025 together form the main data protection law. — [ICLG Egypt 2026](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/); [English text of the regulations, Sedona Conference](https://www.thesedonaconference.org/sites/default/files/meeting_paper/7.4%20Egypt%20Personal%20Data%20Protection%20Law%20-%20Executive%20Regulations.pdf)
- Compliance deadline: grace period ending 31 October 2026 — [ICLG](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/); "compliance deadline of 1 November 2026" — [LexisMiddleEast / Soliman, Hashish & Partners](https://www.lexismiddleeast.com/eJournal/2026-03-05_1/en). The two sources differ by one day.
- Licence types: controller, processor, or both; cross-border transfer; CCTV; electronic direct marketing. — [ICLG Q7.2](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)
- Licence for both roles: valid for 3 years. Annual fees run from no fee up to 100,000 records to EGP 2m above 5 million records. A licence for one role costs 50% less. — [ICLG Q7.7](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)
- Permit: up to 1 year. Up to 25,000 records it is fee-exempt; above that, fees run from EGP 10,000 to EGP 500,000. A permit for one role also costs 50% less. — [ICLG Q7.7](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)
- Wording point: under the law, a "Licence" is issued to a legal entity, and a "Permit" may be issued to a natural or legal person. — [Law 151/2020, Andersen translation](https://eg.andersen.com/wp-content/uploads/2025/06/Law-No.-151-OF-2020.pdf)
- Processor definition: one who processes "on behalf of the controller, in accordance with the controller's instructions and the agreement concluded with them." — [ICLG](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)
- Controller–processor contract: a written agreement is not explicitly mandatory, but the processor must act on the controller's written instructions. — [ICLG Q9.1](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)
- DPO: mandatory for all legal entities acting as controllers or processors. Individuals are personally responsible for compliance. Failing to appoint one carries a fine of EGP 200,000 to 2m. — [ICLG Q8.1–8.2](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)
- Sensitive data covers mental, psychological, physical or genetic health, biometric data, financial data, religion, political opinion, criminal status, and all children's data. It needs a licence or permit and prior PDPC approval before processing starts. — [ICLG Q2.1, Q7.1, Q7.9](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)
- Cross-border transfer:
  - needs a licence or permit, granted on the adequacy of the destination country;
  - data may go only to the countries named in that licence or permit;
  - the data subject's consent is needed;
  - the destination must give protection not less than the PDPL's.
  — [ICLG Q12.1–12.2](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/); Law Art. 14–16 — [Andersen translation](https://eg.andersen.com/wp-content/uploads/2025/06/Law-No.-151-OF-2020.pdf)
- Breaches: notify the PDPC within 72 hours of becoming aware, and data subjects within 3 working days after notifying the PDPC. Breaches must be kept in a breach register. — [ICLG Q16.2–16.3](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)
- Penalties:

  | Violation | Fine |
  |---|---|
  | No licence or permit | EGP 500,000 – 5m |
  | Security failures or no breach notice | EGP 300,000 – 3m |
  | No DPO | EGP 200,000 – 2m |
  | Electronic direct marketing breaches | EGP 200,000 – 2m |

  Imprisonment is possible, but its terms were not stated. — [ICLG](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)
- Employee data: the employer is the controller. Attendance and time tracking are allowed where needed for work organisation or pay, with notice. Consent is often not the right lawful basis because of the power imbalance. — [ICLG Q15](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)
- Records: processing records and retention periods are required. — [ICLG Q4.1, Q7.1](https://iclg.com/practice-areas/data-protection-laws-and-regulations/egypt/)

**Saudi PDPL (relevant because the server is in Saudi Arabia, and for Saudi clients)**
- Regulated by SDAIA and applicable since 14 September 2023. — [Vigilbase](https://vigilbase.com/learn/saudi-pdpl)
- The controller must notify SDAIA within 72 hours of a breach that could cause harm (Implementing Regulation Art. 24). — [Vigilbase](https://vigilbase.com/learn/saudi-pdpl); [BD Emerson](https://www.bdemerson.com/article/saudi-pdpl)
- Transfers abroad follow PDPL Art. 29 and the Transfer Regulation v2.0 (August 2024). The routes are adequacy, standard contractual clauses, binding common rules or certification. A risk assessment is required for exempted transfers and for continuous transfers of sensitive data. Fines go up to SAR 5m and can be doubled for a repeat. — [BD Emerson](https://www.bdemerson.com/article/saudi-pdpl)

**UAE PDPL**
- Federal Decree-Law No. 45 of 2021 entered into force on 2 January 2022. — [Digital Policy Alert](https://digitalpolicyalert.org/event/39181-federal-decree-by-law-no-45-of-2021-concerning-the-protection-of-personal-data-enters-into-force)
- The controller must appoint a processor with "sufficient guarantees" of technical and organisational measures. Article 8 lists the processor's obligations. — [Decree-Law text](http://protection-data.ae/wp-content/uploads/2023/10/federal-decret-law-45-uae.pdf)
- Status of the executive regulations: not confirmed in this session. Flag it. DIFC and ADGM have their own separate data laws.

**EU GDPR**
- Article 28(3) requires a binding processor contract that sets out the subject matter, duration, nature and purpose of processing, data types and categories of data subject. It must oblige the processor to:
  - (a) process only on documented instructions;
  - (b) keep staff under confidentiality;
  - (c) apply Art. 32 security;
  - (d) follow the sub-processor conditions;
  - (e) help with data subject rights;
  - (f) help with Art. 32–36 duties;
  - (g) delete or return data at the end;
  - (h) make information available and allow audits.

  — [GDPR Art. 28, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj). This comes from the regulation text; the page was not fetched in this session.

### Inferences
- **Controller vs processor:** each client company is the controller of its employees' data. The Team Scheduler operator is the processor. The operator is a controller only for its own account, billing and marketing data.
- **Licensing:** once a company exists, a processor licence (or a permit while the founder is still an individual) from the PDPC appears to be needed. Record volume is probably below 100,000, which could fall in the no-fee band. Volume does not remove the licence requirement itself.
- **Sensitive data:** sick or absence status is likely health data, so it is sensitive. Coaching notes could hold sensitive content too. Expect a need for PDPC prior approval. Data minimisation helps: store "absent – sick" without medical detail.
- **Saudi hosting:** storing Egyptian clients' employee data on Oracle Cloud in Saudi Arabia is a cross-border transfer under Egyptian law. It needs a transfer licence or permit naming Saudi Arabia. Moving to an Egyptian region would avoid this. A lawyer must confirm both points.

### Gaps
- Exact PDPC application procedure, online portal, and processing time for a licence or permit: not found.
- Cross-border transfer licence fees (the regulations contain a fees section): not extracted.
- Imprisonment ranges under PDPL: not found.
- UAE PDPL executive regulations status: not found.

## Contract set for B2B SaaS and what each document must include

### Takeaway
Two free, reputable standard sets cover most of the needed documents: Common Paper and Bonterms, both under CC BY 4.0. Each needs a DPA that meets GDPR Art. 28 and Egypt PDPL written-instruction rules. Electronic signatures are legally recognised in Egypt under Law 15 of 2004.

### Cited Findings
- Common Paper Cloud Service Agreement (current version 3.0) is "free to use and modify under CC BY 4.0", provided the attribution stays in. The structure is an Order Form plus Key Terms on a Cover Page, with Standard Terms and an optional SLA. A Common Paper DPA is available. — [Common Paper](https://commonpaper.com/standards/cloud-service-agreement/)
- Common Paper v1 includes an SLA template, limitation of liability (s.9) and definitions such as Force Majeure (s.15.13). — [Common Paper CSA v1 PDF](https://commonpaper.com/wp-content/uploads/2022/07/Common-Paper-Cloud-Service-Agreement-v1-SLA-cover-page-and-standard-terms.pdf) (2022 version; use 3.0)
- Bonterms Cloud Terms v1.0 is free under CC BY 4.0. A Cover Page names the DPA and SLA. It covers support and SLA (s.7.2), and gives no warranty, indemnity or SLA for trials and betas. — [Bonterms](https://bonterms.com/standard/bonterms-cloud-terms-v1)
- E-signatures: Law No. 15 of 2004, adopted 21 April 2004, recognises e-signatures and created ITIDA. Article 15 applies the Evidence Law to the proof of electronic writings and signatures. — [WIPO Lex](https://www.wipo.int/wipolex/en/legislation/details/13546). Executive regulations: [ITIDA](https://www.itida.gov.eg/English/Documents/4.pdf). Recognised since 2004. — [DocuSign Egypt](https://www.docusign.com/products/electronic-signature/legality/egypt)
- Arbitration clauses under Egyptian law can be assigned, subject to formalities. — [Lexology](https://www.lexology.com/library/detail.aspx?g=43d4d09e-56a0-4fe3-9c26-3a028dc548b0)

### Inferences
These are checklists drawn from the standard sets above and GDPR Art. 28. A lawyer must tailor them.

- **Master Subscription Agreement / Terms of Service:**
  - access licence, counted per agent seat;
  - restrictions;
  - fees, invoicing and late payment;
  - price changes on renewal with notice;
  - term and auto-renewal;
  - termination for breach or insolvency;
  - data export window, then deletion;
  - provider keeps ownership of the software IP; customer keeps its data;
  - feedback licence;
  - confidentiality;
  - limited warranties;
  - liability cap, commonly 12 months' fees, with carve-outs. This is common market practice; no source was fetched to confirm it.
  - IP indemnity;
  - governing law and disputes;
  - force majeure.
- **Order Form:**
  - parties, plan, seats, price and currency;
  - VAT treatment (zero-rated export or 14%);
  - start date and term;
  - payment method;
  - which DPA and SLA apply.
- **SLA:**
  - uptime % and how it is measured (monthly; maintenance excluded);
  - service credits and how to claim them;
  - support hours and response times by severity;
  - credits are the sole remedy.
- **DPA:** the GDPR Art. 28(3) items (a)–(h) listed under Data protection, plus Egypt PDPL items:
  - processing only on written instructions;
  - breach notice to the client fast enough for its 72-hour PDPC deadline;
  - transfer locations (Saudi region) and the client's transfer licence or permit;
  - sub-processors (Oracle);
  - sensitive data handling;
  - return or deletion when the contract ends.
- **Other documents:**
  - Privacy Policy: for the operator's own controller processing.
  - Acceptable Use Policy.
  - Security annex: encryption, access control, backups, logging, incident response.
  - NDA: Common Paper also has a mutual NDA standard; it was not fetched.
  - Pilot / proof-of-concept terms: no warranty or SLA, fixed end date, data deletion (compare Bonterms' "Trials and Betas" term).
  - Reseller / partner agreement.
- **Disputes:** choose between Egyptian courts, CRCICA arbitration (Cairo), and DIFC or ADGM for Gulf clients.

### Gaps
- No source fetched for typical SLA uptime figures or for liability-cap market norms.
- CRCICA rules and fees: not fetched.
- DIFC and ADGM clauses: not fetched.
- ICC model contracts and their licence: not found.
- Bonterms DPA / SLA and Common Paper NDA / pilot / partner templates: not individually verified.
- Whether a plain click-through e-signature, without an ITIDA-licensed certificate, carries full evidential weight in Egypt: needs a lawyer.

## Protecting the software, brand and business (IP, insurance)

### Takeaway
Under Egypt's IP Law 82 of 2002, copyright is automatic, and software can be deposited with ITIDA. Trademark official fees are low: one 2026 vendor quotes EGP 3,500–5,500 per class plus EGP 1,000–2,000 for the certificate. Insurance was not researched to a usable level.

### Cited Findings
- Software code is registered with ITIDA. — [Al Tamimi](https://www.tamimi.com/law-update/march-2020/articles/insight-into-the-protection-and-enforcement-of-intellectual-property-rights-in-egypt/) (2020, older than 2025)
- ITIDA confirms that copyright protection is automatic under Egyptian law. — [Egypt's USTR 2019 submission](https://downloads.regulations.gov/USTR-2018-0037-0063/attachment_1.pdf) (2019)
- Law 82/2002: the registration fee is capped at EGP 1,000 per work, and a deposit certificate costs at most EGP 1,000. Trademark fees are capped at EGP 5,000 in total. A mark lasts 10 years and is renewable. — [WIPO Lex, Law 82/2002](https://www.wipo.int/wipolex/en/legislation/details/22066)
- Trademark fees per vendor: filing EGP 3,500–5,500 per class; certificate EGP 1,000–2,000. — [Legacy Partners, 2026](https://legacypartners.global/country/trademark-registration-egypt/)
- The statutory caps and the 2026 vendor quotes conflict. Fees may have been updated since 2002; check with the Trademark Office.

### Inferences
- Deposit the source code with ITIDA as evidence of authorship and date. File a trademark for "Team Scheduler" in Nice class 42 (SaaS) and possibly class 9. The name is descriptive, which may make registration difficult; a lawyer should check.

### Gaps
- ITIDA software deposit procedure, current fee and timeline: not found.
- Trademark timeline in Egypt: not found.
- Professional indemnity and cyber insurance availability in Egypt for a small software firm: not found.
- Egyptian domain (.eg) registration rules: not researched.
