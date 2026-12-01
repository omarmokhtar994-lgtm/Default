# Production hosting for Team Scheduler (cheapest reliable option, Egypt first)

All pages below were read on 2026-12-01 (Africa/Cairo, UTC+2). Prices are the provider's list prices as shown on that day. Hetzner shows prices excluding VAT; whether VAT applies to an Egyptian buyer was not checked. US providers list USD prices before tax. A separate Firecrawl research job (task `kedabwm4x`) was started to collect Vultr, Linode, Lightsail, EC2 (Bahrain/UAE), Azure (UAE North/Qatar), GCP (Doha/Dammam), Contabo, OVH and SLA figures. Its result goes to the main conversation, not into these notes. Treat every price marked "not found" here as still open until that result is merged.

## 1. Is Oracle Cloud Always Free allowed and suitable for commercial production? What does Pay As You Go cost for the same A1 shape?

### Takeaway
Always Free has **no SLA and no Oracle Support**. An instance can be reclaimed when it sits idle for a week. Oracle's current docs also say an Always Free-only tenancy gets **2 OCPU / 12 GB** of A1, not the 4 OCPU / 24 GB the app runs on today. Upgrading to Pay As You Go keeps the free allowance, adds support and an SLA, and stops idle reclamation. Depending on which Oracle source is right, the current 4 OCPU / 24 GB shape then costs about **US$0 to US$27 a month**. At full list rate it would be US$55.48 a month.

### Cited Findings
- **No SLA, no support:** "Oracle Cloud Free Tier does not include SLAs. Community support through our forums is available to all customers. Customers using only Always Free resources are not eligible for Oracle Support." Always Free services are also available on paid accounts that use universal credit pricing. — [Oracle Free Tier FAQ](https://www.oracle.com/cloud/free/faq/) (page metadata says last updated 2024-09-10: possibly outdated)
- **Abandoned accounts:** an account left idle for 30 days or more may be deemed abandoned and become eligible for suspension or termination. — [Oracle Free Tier FAQ](https://www.oracle.com/cloud/free/faq/)
- **Idle-instance rule:** "Idle Always Free compute instances may be reclaimed by Oracle." An instance counts as idle when, over a 7-day period, all of these are true:
  - 95th-percentile CPU utilisation is below 20%.
  - Network utilisation is below 20%.
  - Memory utilisation is below 20% (A1 shapes only).

  Source: [OCI docs, Always Free Resources](https://docs.oracle.com/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) (last modified 2026-06-12).
- **A1 free allowance (docs):** "All tenancies get the first 1,500 OCPU hours and 9,000 GB hours per month for free for VM instances using the VM.Standard.A1.Flex shape... For Always Free tenancies, this is equivalent to 2 OCPUs and 12 GB of memory." — [OCI docs](https://docs.oracle.com/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)
- **A1 free allowance (price list), which contradicts the docs:**
  - Part B93297, "Compute - Standard - A1 - OCPU": US$0 for 0–3,000 OCPU-hours a month, then US$0.01 per OCPU-hour. Oracle notes that "OCPUs equate to vCPUs" on Arm.
  - Part B93298, "A1 - Memory": US$0 for 0–18,000 GB-hours a month, then US$0.0015 per GB-hour.
  - Both are Pay As You Go, region "global", in the price list published 2026-11-02.

  Sources: [Oracle price API B93297](https://apexapps.oracle.com/pls/apex/cetools/api/v1/products/?partNumber=B93297&currencyCode=USD), [B93298](https://apexapps.oracle.com/pls/apex/cetools/api/v1/products/?partNumber=B93298&currencyCode=USD). The docs (1,500 / 9,000) and the price list (3,000 / 18,000) conflict.
- **Out of host capacity:** an "out of host capacity" error means a temporary lack of Always Free shapes in the home region. Oracle suggests trying another availability domain, waiting, or upgrading to Pay As You Go. "Oracle doesn't charge for Always Free resources after you upgrade." Always Free instances must be in the tenancy's home region. — [OCI docs](https://docs.oracle.com/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)
- **Oracle Object Storage:**
  - Standard: first 10 GB a month free, then US$0.0255 per GB-month.
  - Infrequent Access: US$0.01 per GB-month above 10 GB.
  - Archive: US$0.0026 per GB-month above 10 GB.
  - Requests: first 50,000 a month free.

  Source: [Oracle price API B91628](https://apexapps.oracle.com/pls/apex/cetools/api/v1/products/?partNumber=B91628&currencyCode=USD), list published 2026-11-02.
- Oracle's contract documents have a separate "Oracle Always Free Cloud Services" section (section 7 of the Pillar document). I saw only the heading, not its text. — [Oracle PaaS and IaaS Pillar Document](https://www.oracle.com/contracts/docs/paas_iaas_pub_cld_srvs_pillar_4021422.pdf)

### Inferences
- **Cost of 4 OCPU / 24 GB at 730 hours a month:** 2,920 OCPU-hours and 17,520 GB-hours.
  - If the price list's 3,000 / 18,000 allowance applies to a Pay As You Go account, the shape is **US$0 a month**.
  - If the docs' 1,500 / 9,000 allowance applies: 1,420 × 0.01 + 8,520 × 0.0015 = **about US$26.98 a month**.
  - With no allowance at all: 29.20 + 26.28 = **US$55.48 a month**.

  These are arithmetic on Oracle's list prices, before tax.
- The prices are listed as region "global", so the same A1 rate should apply in Jeddah, Riyadh, Abu Dhabi and Dubai. I did not confirm this region by region.
- The 4 OCPU / 24 GB instance running today is above what the docs now say an Always Free-only tenancy gets. That suggests it either predates a reduction or the account is already upgraded. Check the account type in the console.
- The CP-SAT workload is bursty: 5 to 30 minute runs, then idle. On an Always Free account it could meet the 7-day idle test in quiet weeks, which leaves the server exposed to reclamation. Upgrading to Pay As You Go removes that risk, according to the community guide below; Oracle's own wording only says idle *Always Free* instances may be reclaimed.
- **Verdict:** use Always Free as staging, not as the paid client's production server unless the account is upgraded. No SLA and no support is a bad position for a paying B2B client.

### Gaps
- I did not read the Oracle Cloud Services Agreement text that would say whether Always Free may be used commercially. No sourced statement either way.
- Oracle's compute SLA percentage for paid accounts: not found.
- A third-party guide (rythium.com) says Always Free stays free "as long as you stay in your home region, under the limits, and keep the resources in use". This is not Oracle's own wording; use it only as context. — [rythium.com](https://rythium.com/oracle-cloud-free-tier/)

## 2. Current prices for 4 vCPU / 8–16 GB servers across providers and regions, with latency notes

### Takeaway
Hetzner Cloud in Germany and Finland is by far the cheapest.
- Shared: CX33 (4 vCPU / 8 GB) €8.99 a month, CAX21 (4 Arm / 8 GB) €10.99, CX43 (8 vCPU / 16 GB) €16.49.
- Dedicated: CCX23 (4 dedicated vCPU / 16 GB) €73.49 to €86.49 a month.

The cheap "Cost-Optimized" plans were marked "currently unavailable" when I checked. Hetzner raised prices on 1 April 2026.

DigitalOcean costs:
- US$48 a month for 4 shared vCPU / 8 GB.
- US$84 for 4 CPU-Optimized vCPU / 8 GB.
- US$126 for 4 vCPU / 16 GB General Purpose.

The prices for Gulf hyperscaler regions and other VPS providers are still open (task `kedabwm4x`). I found no public self-serve cloud price list from a provider with a data centre in Egypt.

### Cited Findings

**Hetzner Cloud.** Shared plans are now branded "Cost-Optimized" (CX, CAX) and "Regular Performance" (CPX). Dedicated plans are "General Purpose" (CCX). All prices below are EUR a month excluding VAT.

Cost-Optimized, NBG1 and HEL1, 20 TB traffic, every plan marked "This product is currently unavailable. Please check back later.":

| Plan | vCPU | RAM | Disk | €/month |
|---|---|---|---|---|
| CX23 | 2 Intel/AMD | 4 GB | 40 GB | 5.99 |
| CX33 | 4 Intel/AMD | 8 GB | 80 GB | 8.99 |
| CAX21 | 4 Ampere Arm | 8 GB | 80 GB | 10.99 |
| CX43 | 8 Intel/AMD | 16 GB | 160 GB | 16.49 |
| CAX31 | 8 Ampere Arm | 16 GB | 160 GB | 21.49 |

Hetzner explains the limited availability: these plans use older hardware generations, "this resource-saving use means that the number of available servers is limited". — [Hetzner Cost-Optimized](https://www.hetzner.com/cloud/cost-optimized/)

Regular Performance (AMD, shared), 20 TB traffic in the EU. The page extract showed different prices per location:

| Plan | vCPU | RAM | Disk | HEL1 €/month | NBG1 €/month | SIN €/month |
|---|---|---|---|---|---|---|
| CPX32 | 4 | 8 GB | 160 GB | 30.49 | 35.99 | 49.49 |
| CPX42 | 8 | 16 GB | 320 GB | 59.49 | 69.99 | not listed |

US CPX31 (4 vCPU / 8 GB) is €62.99. Some plans were marked unavailable at some locations. Some numbers in the extract look garbled, for example a SIN hourly price of €7.40; check them in the console. — [Hetzner Regular Performance](https://www.hetzner.com/cloud/regular-performance/)

General Purpose (dedicated AMD vCPU), 20 TB traffic in the EU:

| Plan | vCPU | RAM | Disk | HEL1 €/month | NBG1 €/month | US €/month | SIN €/month | €/hour |
|---|---|---|---|---|---|---|---|---|
| CCX13 | 2 | 8 GB | 80 GB | 36.99 | 43.49 | not listed | not listed | not listed |
| CCX23 | 4 | 16 GB | 160 GB NVMe | 73.49 | 86.49 | 87.99 | 108.99 | 0.1178 |
| CCX33 | 8 | 32 GB | not listed | 117.99 | 138.99 | not listed | not listed | not listed |

— [Hetzner General Purpose](https://www.hetzner.com/cloud/general-purpose/)

Other Hetzner facts:
- Cloud locations: Falkenstein, Nuremberg, Helsinki, Hillsboro, Ashburn and Singapore.
- Hetzner advertises a 99.9% uptime SLA with credits, 24/7 email support, ISO/IEC 27001 for its DE/FI parks, and BSI C5 certification.
- IPv4 is shown as a separate option ("IPv6 only / Primary IPv4"); I did not capture its price.

  Source: [Hetzner Cloud](https://www.hetzner.com/cloud/pricing).
- Hetzner's statement on price adjustment is dated 23 February 2026, effective 1 April 2026. — [Hetzner statement](https://www.hetzner.com/pressroom/statement-price-adjustment/)
  - Secondary reports: cloud servers in Germany and Finland went up 30–37% ([LinkedIn post](https://www.linkedin.com/posts/blagoculjak_hetzner-just-raised-prices-its-still-the-activity-7431961413146845184-lafx)).
  - A forum example: CPX41 in HEL1 went from €24.70 to €32.49 excluding VAT ([Cloudron forum](https://forum.cloudron.io/topic/15111/hetzner-price-increases-by-20-30-other-hosting-providers-soon-to-follow/30?page=3)).
  - Cause given: higher memory and storage costs ([Fudzilla](https://fudzilla.com/hetzner-whacks-prices-again-as-memory-costs-bite/)).

**DigitalOcean** (USD a month, 5,000 GiB transfer each), from [DigitalOcean Droplet pricing](https://www.digitalocean.com/pricing/droplets):

| Plan | vCPU | RAM | Disk | US$/month |
|---|---|---|---|---|
| Basic | 4 shared | 8 GiB | 160 GiB SSD | 48 |
| CPU-Optimized | 4 dedicated | 8 GiB | 50 GiB | 84 |
| General Purpose | 4 dedicated | 16 GiB | 50 GiB | 126 |

Backups add 20% of the Droplet price (weekly) or 30% (daily). Usage-based backups start at US$0.01 per GiB-month. The page does not state an SLA.

**Providers in Egypt:**
- **Orange Egypt Business:** sells VPS hosting from its own data centres "since 1996", at three sites in Cairo and Alexandria. It claims "Service level guaranteed" but publishes no specs or prices on the page; orders go through hosting.orange.eg. — [Orange Egypt hosting](https://www.orange.eg/en/business/business-solutions/hosting-and-data-center)
- **HOSTKEY:** lists Egypt (Cairo) as a Middle East VPS location with a 99.9% SLA, but the page says "VPS servers in the Middle East will be available soon". No Egypt plans or prices were shown. Its other Middle East locations: Dubai, Tel Aviv, Riyadh. — [HOSTKEY Middle East](https://hostkey.com/vps/middle-east/)
- **Raya Data Center** advertises local cloud services; its cloud-services page returned 404. No price found. — [Raya Data Center Facebook post](https://www.facebook.com/100076181437531/posts/where-your-data-is-hosted-mattersfor-businesses-operating-in-egypt-hosting-local/971736915375681/)
- **NTRA licence:** on 15 June 2026 the National Telecommunications Regulatory Authority licensed Hassan Allam Digital Infrastructure to build and operate data centres and provide cloud services in Egypt. — [AABDC Egypt](https://www.aabdcegypt.com/blogs/post/egypt-data-centers-cloud-infrastructure)
- **No hyperscaler region in Egypt:** Microsoft's live regions nearest Egypt are South Africa, the UAE and Qatar. Saudi Arabia East is "scheduled to become available in Q4 2026". — [AABDC Egypt](https://www.aabdcegypt.com/blogs/post/egypt-data-centers-cloud-infrastructure)
- **Government plans:** Egypt plans 5 to 7 "mega data centres" over 4 to 5 years. — [Forbes Middle East](https://www.forbesmiddleeast.com/innovation/artificial-intelligence-machine-learning/egypt-to-build-up-to-seven-mega-data-centers-as-it-targets-%2412b-in-digital-exports)
- **Khazna Data Centers** (G42) is linked to Egyptian data centre investment. — [Yahoo Finance report summary](https://uk.finance.yahoo.com/news/egypt-data-center-market-investment-102000326.html)

### Inferences
- **For CP-SAT, dedicated vCPUs matter.** A run uses several cores for 5 to 30+ minutes. Hetzner says shared plans are for "low to medium CPU usage" and dedicated plans for "constantly high CPU usage". Before committing, benchmark a real run on the cheap shared CX43 or CAX31 against a CCX23.
- **Cheapest reliable choice:**
  - Hetzner CCX23 in HEL1: €73.49 a month for 4 dedicated vCPU / 16 GB, with a 99.9% SLA.
  - Hetzner CX43 or CAX31: €16.49 to €21.49 a month, if shared CPU performs acceptably and stock is available.
  - Oracle A1 4 OCPU / 24 GB on Pay As You Go in a Gulf region: US$0 to US$27 a month (question 1). This is cheapest, but Arm.
- **Egypt-hosted options need a sales enquiry.** No list prices were found (Orange Egypt, Raya, Link Datacenter).

### Gaps
- Still to collect, all pending task `kedabwm4x`:
  - Vultr, Akamai/Linode, Contabo and OVHcloud plan prices (their pricing pages rendered empty to the scraper).
  - AWS Lightsail and EC2 hourly prices in me-south-1 (Bahrain) and me-central-1 (UAE).
  - Azure prices in UAE North and Qatar Central.
  - GCP prices in me-central1 (Doha) and me-central2 (Dammam).
- Latency to Cairo: no sourced measurements found for any provider.
- Telecom Egypt / WE, e& Egypt and Khazna Egypt public cloud price lists: not found. Whether Microsoft or AWS has announced an Egypt region: not found.
- Hetzner IPv4 add-on price and VAT treatment for Egyptian customers: not captured.

## 3. Does Egyptian law require Egyptians' personal data to be stored in Egypt, or restrict cross-border transfer? Same question for Saudi and UAE

### Takeaway
Egypt has **no strict localisation rule** in what I found. However, storing personal data on servers outside Egypt (Hetzner Germany, Oracle Riyadh, AWS Bahrain) **is itself a "cross-border transfer"**. It needs a separate PDPC licence or permit, and the destination must give protection at least equal to Egypt's.
- The executive regulations are Ministerial Decision 816/2025, issued 1 November 2025.
- The compliance grace period ended around **1–2 November 2026**, so this already applies.
- Penalty for an unlicensed transfer: a fine of EGP 500,000 to 5,000,000 and/or at least 3 months in prison.
- Health data (sick records) is sensitive and needs explicit written consent and stronger security.
- Hosting inside Egypt avoids the transfer licence; the general controller or processor licence is still needed.

Saudi Arabia and the UAE allow transfers under conditions (adequacy or safeguards). No general localisation rule was found for private-sector employee data.

### Cited Findings
- **The law:** Law 151/2020, Article 1, defines "cross-border transfer" to include storing. Article 14 says transferring personal data to a foreign country, "or its storage" there, is a cross-border transfer. Storage abroad is allowed only with a PDPC licence or permit, separate from the general licence. The framework is in Article 16 of the Executive Regulations (Decree 816/2025).
  - The licence names destination countries; the PDPC assesses whether each one is adequate. The destination must protect data at least as well as Egypt.
  - Article 15 has narrow exceptions, such as the data subject's explicit consent.
  - Foreign cloud hosting (AWS, Azure, Microsoft 365, Workday and so on) counts as a transfer.
  - Licence fee: 50% of the controller/processor fee for the same record-count tier.
  - Penalty: at least 3 months in prison and/or a fine of EGP 500,000–5,000,000 for transfers that breach Articles 14–16; doubled for repeat offences.
  - Deadline: a transfer licence was needed by about 2 November 2026.

  Source: [Consortio Law Firm, 2026-06-23](https://consortiolawfirm.com/cross-border-data-transfer-egypt-pdpl/).
- **The regulations:**
  - Ministerial Decision No. 816/2025, formally issued 1 November 2025, made public 25 December 2025, compliance by 1 November 2026.
  - Transfers to non-Egyptian locations, "including cloud environments", need a licence or authorisation. An adequacy framework is still to come.
  - The application must give the destination country, storage locations, security measures, categories and volumes of data, and retention periods. Transfer impact assessments are expected.
  - Sensitive data needs written consent.

  Source: [CMS, 2026-01-13](https://cms.law/en/are/legal-updates/egypt-s-pdpl-executive-regulations-issued-one-year-compliance-countdown-begins).
- **Decision number conflict:** Chambers calls it "Decision No. 81 of 2025" ([Chambers](https://chambers.com/articles/a-first-look-at-egypt-s-personal-data-protection-executive-regulations)). CMS and Soliman, Hashish & Partners say 816/2025 ([Lexis Middle East](https://www.lexismiddleeast.com/eJournal/2026-03-05_1/en)). 816 is probably correct; 81 is likely a truncation.
- **Licensing (Chambers summary):**
  - Most controllers and processors need a PDPC licence (ongoing) or permit (time-bound).
  - Article 19: entities holding 1 to 100,000 personal data records are exempt from licence fees.
  - Article 27: the cross-border licence fee is 50% of the controller/processor fee.
  - Article 14: explicit written consent for sensitive data and stricter security.
  - Articles 7–12: DPO registration.

  Source: [Chambers](https://chambers.com/articles/a-first-look-at-egypt-s-personal-data-protection-executive-regulations).
- **No adequacy list yet.** "No adequacy list has been published." Data stored inside Egypt is ordinary storage; data stored abroad needs Article 14 authorisation. — [Raversys](https://raversys.co.uk/resources/egypt-pdpl-executive-regulations-architecture) (consultancy, secondary)
- **PDPC guideline:** foreign cloud hosting needs a supplementary approval, §2.2(a) of the PDPC "Licenses and Permits" guideline. — [Stackweaver, citing the archived PDPC PDF](https://stackweaver.cloud/atlas/egypt/), [PDPC Licenses and Permits (archived)](https://web.archive.org/web/20260205103005id_/https://pdpc.gov.eg/assets/pdf-data/Guidelines/Licenses%20and%20Permits.pdf)
- **Saudi Arabia (PDPL, Royal Decree M/19, amended 2023):**
  - In force 14 September 2023; the grace period ended 14 September 2024 ([Axipro](https://axipro.co/pdpl/)).
  - Transfers abroad follow the purposes, conditions and safeguards in the law and SDAIA's Regulation on Personal Data Transfer outside the Kingdom ([Crosstride, 2026-11-28](https://www.crosstride.com/blog/uae-pdpl-vs-saudi-pdpl/)).
  - Article 29 allows a transfer only for a permitted purpose and on conditions, including no prejudice to national security ([GovernanceDocs](https://governancedocs.com/saudi-pdpl/)).
- **UAE (Federal Decree-Law No. 45 of 2021):**
  - Transfer is allowed to an adequate destination, or under conditions such as contractual safeguards or consent. The executive regulations had not been published as of 28 November 2026 ([Crosstride](https://www.crosstride.com/blog/uae-pdpl-vs-saudi-pdpl/)).
  - Article 22 allows transfers the UAE Data Office approves ([Circle HQ](https://circleheadquarters.com/guides/gulf-data-rules-for-teams-in-egypt/)).

### Inferences
- **For an Egyptian client, any server outside Egypt triggers the transfer licence.** That covers Hetzner DE/FI, Oracle Riyadh/Jeddah and AWS Bahrain.
  - The client is the controller, so the licence is most likely the client's (with Team Scheduler as processor). The client may also need consent for health data.
  - Hosting in Egypt (Orange Egypt, Raya and similar) avoids the transfer licence but costs more and has no public price list.
  - **This is a decision for the owner and the client's lawyer**, not a technical one. Get a short opinion from an Egyptian firm before signing.
- Small clients (under 100,000 records) are exempt from licence fees. The licence obligation itself still applies.
- For Gulf clients, a Saudi region (Oracle Jeddah or Riyadh) or a UAE region makes Saudi and UAE transfer questions simpler. I did not confirm whether Saudi sector rules (for example NCA cloud controls for government work) apply to private contact centres.

### Gaps
- Primary Arabic text of Decree 816/2025, Articles 14–16: not read directly.
- Whether the transfer licence must be held by the client (controller), the SaaS vendor (processor), or both: not stated explicitly in the sources read.
- Saudi and UAE penalty amounts and sector-specific localisation rules: not verified.

## 4. Backups off the server: cheapest object storage, with prices

### Takeaway
For a small SQLite database (well under 10 GB), Cloudflare R2, Backblaze B2 and Oracle Object Storage all have a **free first 10 GB**, so off-site backup can cost **US$0 a month**. Hetzner Storage Box BX11 costs €3.20 a month for 1 TB, with SFTP, Borg and Restic access and 10 snapshots. Note that backups stored abroad count as a cross-border transfer for Egyptian data (question 3).

### Cited Findings
- **Hetzner Storage Box BX11:** 1 TB, €3.20 a month excluding VAT, Germany or Finland. SFTP, BorgBackup and Restic; 10 snapshots. — [Hetzner Storage Box](https://www.hetzner.com/storage/storage-box/)
- **Backblaze B2:** US$6.95 per TB-month; first 10 GB always free.
  - Free egress up to 3 times the average monthly storage, then US$0.01 per GB. Unlimited free egress through partner CDNs (Cloudflare, Vultr and others).
  - No minimum file size or storage duration fees.

  Source: [Backblaze pricing](https://www.backblaze.com/cloud-storage/pricing).
- **Cloudflare R2 Standard:** US$0.015 per GB-month.
  - Class A operations US$4.50 per million; Class B US$0.36 per million.
  - Free tier: 10 GB-month, 1M Class A and 10M Class B operations a month.
  - Egress free.

  Source: [Cloudflare R2 pricing](https://developers.cloudflare.com/r2/pricing/).
- **Oracle Object Storage:** first 10 GB free, then US$0.0255 per GB-month; Archive US$0.0026 per GB-month. — [Oracle price API](https://apexapps.oracle.com/pls/apex/cetools/api/v1/products/?partNumber=B91628&currencyCode=USD)
- **DigitalOcean Droplet backups:** 20% (weekly) or 30% (daily) of the Droplet price. — [DigitalOcean](https://www.digitalocean.com/pricing/droplets)

### Inferences
- **Cheapest robust setup:** nightly encrypted Restic or Borg to a Storage Box or R2/B2, in a different provider or region from the server. It costs €0 to €3.20 a month. Encrypting on the client keeps health data unreadable at the storage provider.

### Gaps
- Hetzner Object Storage price: not on the page read. AWS S3 me-south-1 price: pending task `kedabwm4x`.

## 5. Uptime SLA each provider gives at this tier, and what a small SaaS should promise

### Takeaway
- Hetzner Cloud: **99.9%** with credits.
- Oracle Always Free: **no SLA**.
- HOSTKEY: 99.9%.
- DigitalOcean, Vultr, Linode, OVH, Contabo and paid OCI: SLAs not captured yet.

Promise clients no more than the provider's SLA minus your own risk, so about 99.5% a month, excluding announced maintenance. A 30-minute solver run is batch work, not an always-on API.

### Cited Findings
- Hetzner Cloud: "An SLA with 99.9% guaranteed uptime and clearly defined credits", plus 24/7 email support. — [Hetzner Cloud](https://www.hetzner.com/cloud/pricing)
- Oracle Free Tier does not include SLAs. — [Oracle FAQ](https://www.oracle.com/cloud/free/faq/)
- HOSTKEY: 99.9% SLA. — [HOSTKEY](https://hostkey.com/vps/middle-east/)

### Inferences
- A single server can reach about 99.5–99.9% at best. A promise above the host's SLA is not supportable without a second server.
- The figure for clients (99.5% excluding maintenance) is a reasoned suggestion, not a sourced standard.

### Gaps
- SLA percentages for DigitalOcean, Vultr, Linode, OVH, Contabo and OCI compute: pending task `kedabwm4x` or not found.

## 6. Recommendation inputs: the 2–3 cheapest reliable options per client type, with total monthly cost

### Takeaway
All totals below exclude domain and email, which were not priced (see Gaps).

**(a) Egyptian client with Egyptian employee data.** Either host in Egypt (price by quote only) or host abroad once the client holds a PDPC transfer licence.
- Cheapest abroad: Oracle A1 on Pay As You Go (US$0 to US$27 a month) + B2/R2 backup (US$0).
- Or Hetzner CCX23 HEL1 (€73.49) + Storage Box (€3.20) = **€76.69 a month** excluding VAT.

**(b) Gulf client.** Oracle A1 on Pay As You Go in Jeddah or Riyadh (US$0 to US$27 a month) + backup in a second Oracle region or R2 (US$0). Hyperscaler alternatives in Bahrain or the UAE are still being priced.

**(c) Client elsewhere.** Two Hetzner options:
- CX43 or CAX31 (€16.49 to €21.49) + Storage Box (€3.20) = **€19.69 to €24.69 a month**, if the shared CPU benchmarks well and stock is available.
- CCX23 (€73.49 to €86.49) + €3.20 = **€76.69 to €89.69 a month**.

### Cited Findings
- See the sources in questions 1–5 for every component price: Hetzner, Oracle price API, Backblaze, Cloudflare R2, DigitalOcean.

### Inferences
- The totals are sums of the cited list prices. They are not quotes and exclude VAT and tax.
- The cheapest serious option overall is upgrading the existing Oracle account to Pay As You Go. It keeps the same box, gains an SLA and support, and stops idle reclamation. Add a budget alert and compartment quota to cap spend.
- Hetzner's dedicated CCX23 is the predictable fallback if Oracle capacity or Arm performance is a problem.

### Gaps
- Domain and email prices were not researched in this pass:
  - .com or .eg registration and renewal.
  - Email for 1–3 mailboxes (Zoho, Google Workspace, Microsoft 365, or a free tier such as Cloudflare Email Routing for forwarding).
- Measured latency from Cairo to Helsinki, Nuremberg, Riyadh, Jeddah, Bahrain and UAE regions: not found.

## Addendum: official-page prices and SLAs (Firecrawl extract, as of 2026-12-01)

Official provider pages only; no conversions; "not found" means the fetched page did not expose it.

| Provider | Plan | vCPU / RAM | Price | Notes | Source |
|---|---|---|---|---|---|
| Akamai/Linode | Shared CPU 8GB | ? / 8 GB | $40/mo ($0.06/h), 5 TB traffic | taxes collected separately | https://www.linode.com/pricing/ |
| Akamai/Linode | Shared CPU 16GB | ? / 16 GB | $80/mo ($0.12/h), 8 TB | | https://www.linode.com/pricing/ |
| Akamai/Linode | Dedicated 4 vCPU | 4 dedicated / 8 GB | $72/mo ($0.107/h), 5 TB | | https://www.linode.com/pricing/ |
| AWS Lightsail | General purpose | 4 / 16 GB, 320 GB SSD, 6 TB | $84/mo | Bahrain/UAE availability not found | https://aws.amazon.com/lightsail/pricing/ |
| AWS Lightsail | Compute optimized | 4 / 8 GB, 320 GB, 6 TB | $84/mo | | same |
| AWS EC2 | c7g/t4g/m7g/c6i.xlarge, Bahrain/UAE | 4 | price not found | | https://aws.amazon.com/ec2/pricing/on-demand/ |
| Azure | D4as_v5 Linux PAYG | 4 / 16 GiB | $125.56/mo (page default region; UAE/Qatar figure not found) | tax extra | https://azure.microsoft.com/en-us/pricing/details/virtual-machines/linux/ |
| Azure | D4ps_v5 Linux PAYG | 4 / 16 GiB | $112.42/mo (page default region) | tax extra | same |
| Google Cloud | e2/c4a/t2a-standard-4, Doha/Dammam | 4 | not found | | https://cloud.google.com/products/compute/pricing |
| Oracle OCI (Middle East price list) | A1 Flex PAYG | per OCPU / GB | free allowance 3,000 OCPU-hours + 18,000 GB-hours per month; paid rate not exposed on this page | Jeddah, Riyadh, Abu Dhabi, Dubai | https://www.oracle.com/middleeast/cloud/price-list/ |
| Contabo | Cloud VPS 4 | 4 / 8 GB, 100 GB SSD, unlimited traffic | $5.28/mo (24-month term), incl. VAT | region not found | https://contabo.com/en/pricing/ |
| OVHcloud | VPS-2 | 4 / 8 GB, 75 GB NVMe, unlimited | from $8.50/mo | | https://us.ovhcloud.com/vps/ |
| OVHcloud | VPS-3 | 6 / 12 GB, 100 GB NVMe | from $12.32/mo | | same |
| Vultr | 4 vCPU row | | not found (starting $6/mo; Optimized from $30/mo) | | https://www.vultr.com/pricing/ |

Backup storage: Backblaze B2 $6.95/TB-month (egress free up to 3x stored); Cloudflare R2 $0.015/GB-month, 10 GB free, free egress; Hetzner Object Storage €6.49/month base incl. 1 TB + 1 TB egress, excl. VAT (https://www.hetzner.com/storage/object-storage/); AWS S3 Standard $0.023/GB (general table; Bahrain rate not found).

Contractual SLAs: Hetzner Cloud 99.9% monthly (https://www.hetzner.com/legal/cloud-server/); DigitalOcean Droplets 99.99% (https://www.digitalocean.com/sla/cpu-droplets); Akamai/Linode 99.99% GA (https://www.akamai.com/legal/sla-compute); OVHcloud VPS 99.9% (https://us.ovhcloud.com/legal/sla/vps/); Contabo 99.9% annual connectivity in T&Cs (https://contabo.com/en/legal/terms-and-conditions/); AWS EC2 99.5% single instance, 99.99% multi-AZ (https://aws.amazon.com/ec2/sla/); Vultr "100%" claim not verified as contractual; Oracle Compute-specific % not found.
