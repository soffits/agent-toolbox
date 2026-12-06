# Reading messages and recognising campaigns

## Mail over IMAP

- Message IDs are per folder and change after a move.
- Providers add their own spam verdict headers; read them before judging. iCloud example: `X-Apple-MoveToFolder: Junk`, `X-Spam-Flag: yes`, `X-Suspected-Spam: true`. Gmail shows its verdict through labels instead (`[Gmail]/Spam`).
- Deleting when asked is a move to the provider's trash folder (iCloud `Deleted Messages`, Gmail `[Gmail]/Trash`); confirm by RFC `Message-ID` that the message left the spam folder and is in trash. Expunge only if permanent deletion is asked for.
- Checking whether a call or letter could be real: search every configured account and every folder that keeps old mail (an `Archive` folder on many providers), by agency name and its sending domains. Agency portals often send from a no-reply address on a domain that doesn't contain the agency's short name, so a search on the name alone misses them.

## Delivery-scam template (USPS, UPS, FedEx, national posts)

They share features more than exact wording: a held parcel, bad address, 12-48 hour deadline, small redelivery fee, `Dear Customer`, a fake tracking number, a non-carrier link, and a URL path of a random name plus digits like `/TylerBaker7651`. A public sample with the same body but a different name-and-digits path belongs to the same campaign family; it may still be a different operator.

## Government-agency robocalls

Calls claiming a government office, embassy, police or courier with "you have an important document/notice, press a key" are a well-documented campaign family, often run in several languages. Pressing a key leads to a fake officer who asks for ID or bank details and then money.

Real government agencies contact people through their online accounts and mail, never press-a-key robocalls or phone payment demands. Advice for next time: hang up, press nothing, don't call back (pressing a key marks the number as live). Caller ID can be spoofed to a real government number, so a familiar number proves nothing.

Past calls and their reports: the install's notes (`local.md`).

## Source ranking for "did others get it?"

Official brand, postal, bank, police or national fraud-centre advisories > security research with full samples > public DNS/certificate/RDAP records > community reports (say they're weaker).

## Domain timing without visiting the link

Look up RDAP and DNS: registration date, last change, nameservers, A/MX/SPF records. An old domain changed just before the message was "recently repointed"; call it newly registered only if RDAP says so, and hacked only with proof.
