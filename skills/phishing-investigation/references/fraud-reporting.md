# Reporting a scam to a national fraud centre

Many countries run a national fraud reporting service (for example the FTC's ReportFraud in the US, or Canada's Anti-Fraud Centre, CAFC). File only when the user asks, with the service for the country they live in. Most accept reports of attempts with no loss, and many accept anonymous reports.

## What goes in the report

Write the user's account faithfully, in their first person and in the language the form asks for. Label the number as displayed caller ID, since that alone doesn't identify the caller. Leave out key presses, loss, duration, threats and exact times they didn't mention; if the date is approximate, say in the narrative what it's based on. Attach no evidence they didn't provide. Leave out ID, bank and licence numbers unless a field asks for them.

## Filing it, in general

- Use the real browser (a named browser session), since these forms are often heavy client-side apps with bot checks.
- Report anonymously unless the user wants follow-up.
- Before submitting, check the whole text against the user's account. After submitting, check the current page before any retry: a slow confirmation page plus a resubmit can create a duplicate report.
- If the form won't submit (a CAPTCHA that won't pass, a failing uploader), say it wasn't filed and offer the service's phone route. Put the full message text in the narrative so the report doesn't depend on an attachment.
- For an impersonated bank, also report to the bank through its published phishing address. In many countries a scam SMS can be forwarded to 7726 from the phone.

## Example walkthrough: Canada's CAFC

Checked 2026-12-06: start page <https://antifraudcentre-centreantifraude.ca/report-signalez-eng.htm>, form at <https://reportcyberandfraud.canada.ca/>, phone 1-888-495-8501 (weekdays, Eastern time). The element ids below come from the form as checked and may change; when a selector misses, find the field by its label.

1. Click **Report Online** (`#reportFullButton`).
2. Privacy page: tick `#consentOptions`, then Continue.
3. Getting started: choose **Myself** (`#whoYouReportFor0`); "Someone I know" only for a third-party report that was asked for (it adds separate reporter and recipient contact pages). This reveals a checklist; tick `#checkbox-unwantedCall` for a call, text or email with no loss. Then Start report.
4. What happened:
   - Date: the field is a react-datepicker. Text typed into `#incidentDate` (by script, `insertText` or keystrokes) shows in the box but fails validation. Click the input to open the picker, then click the day cell (`.react-datepicker__day--0DD:not(.react-datepicker__day--outside-month)`).
   - Description: the click that picks the date also closes the picker, so a click on the textarea in the same step can miss. Check `document.activeElement.id == 'whatHappened'` before `cdp('Input.insertText', ...)`, then read back the value length. A value set by script leaves this React field empty.
   - Content: the displayed caller ID, date, who they claimed to be, the script ("press 1 to speak to an officer"), and what the user did or didn't do (answer, press a key, call back, give information or money), as they told it.
5. Evidence: optional; Continue.
6. Contact details: click **Skip**, then **Report anonymously** in the dialog. Clicking Continue with the form empty only gives validation errors.
7. Location: city `#generalCity` (focus + insertText). Province is a react-select: focus `#generalProvinceInput`, insertText the name, then click the matching `react-select-*-option-*` element. Coordinate clicks on these inputs can land on the country field above them, so focus by id instead.
8. Review page, then **Submit report**. The thank-you page (`/thankYou-merci`) shows the reference number (format `YYYY-XXXX-XXXX-N`). Submit can bring up an hCaptcha image challenge; if it fails, the page shows "Oops! Your report was not submitted".
9. Download the copy: `cdp('Browser.setDownloadBehavior', behavior='allow', downloadPath=<scratch dir>)`, then click **Download report**; it saves `report-<ref>.pdf` (this works even when `fetch(blobURL)` fails). Check its reference number and narrative.

An anonymous CAFC report can't be updated online; detail is added by phone, quoting the reference. The CAFC analyses reports alongside similar ones; an individual investigation needs separate confirmation.

## After submitting

- File the copy where the user keeps records, read it back and compare SHA-256, then delete the local copy.
- Record it in the user's notes: number or sender, script, verdict and sources, the exact submitted narrative, reference number, how it was filed, archive path and hash.
- Give the user the reference number.
