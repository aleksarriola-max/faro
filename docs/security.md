# Security and safety model

FARO holds the names and places of people on their worst day. This page says what we defend, how, and what is left.

## Who might abuse it

| Threat | Defense | Where it is tested |
| --- | --- | --- |
| A violent ex-partner looks for someone | The person is asked first. A "no" is silent, and that address can never trigger another question to them | `test_no_means_total_silence`, `test_refused_seeker_cannot_ask_again_from_the_same_address` |
| Someone fishes for many people | After 5 searches, or 2 refusals, an address goes to human review | `test_mass_searching_is_stopped` |
| A forged sender says "yes" for someone | Mail that fails SPF or DMARC opens a separate case for review, gets no reply and cannot consent | `test_forged_sender_gets_no_mail_and_cannot_consent` |
| Text that tries to command the agent | The model only fills fixed fields, each checked against the message. Code decides, and replies are templates | `test_invented_names_are_dropped` |
| The model invents or alters a fact | Names, places and contacts must be in the message, and an age must stand alone in it. One retry with the reason, then FARO's own reader | `scripts/redteam.py` |
| An emergency waits on a screen nobody watches | After 10 minutes the coordinators get an email with case numbers only, again every 30 until someone takes it | `test_an_emergency_nobody_takes_is_announced_and_repeated` |
| A secret or a real contact is committed | A scan on every push | `scripts/guard.py` |
| A namesake is confused with the right person | Both surnames, age and place are compared, with at most two candidates asked at a time. The family can answer "not them" | `scripts/simulate.py` |
| Someone guesses a family word | At least 4 letters, 3 different words per address, and the word stops working after 5 wrong ones. It never works for a child or after a no. FARO keeps only a fingerprint, takes the word out of the message before reading it, and never shows it to the team | `tests/test_word.py` |
| A child is contacted by a stranger | The child's yes and two different coordinators | `test_roles_step_up_and_two_person_rule` |
| A death reaches a family through a robot | Held for a person, whatever the reader says the message is. FARO repeats nothing | `test_a_death_is_never_passed_on` |
| A coordinator looks people up out of curiosity | Contact details are hidden, and each look is recorded with a name | same test as roles |
| Someone edits the record afterwards | Each line of the trail includes the hash of the one before. `/health` publishes the last hash, so an outsider can keep a copy | `test_tampering_with_the_trail_shows` |

## The panel (SSOJet)

- OpenID Connect with authorization code, PKCE, state and nonce. The ID token signature is verified.
- Closed until sign-in is configured. Three roles: viewers see cases without places or contacts, coordinators decide, administrators export and audit.
- The role is read on every request: removing someone from the list locks them out at once.
- Deciding about a person, opening a contact or exporting needs a sign-in from the last 30 minutes.
- `FARO_REQUIRE_MFA=1` refuses sessions whose token does not report a second factor. We tested it with our own provider. SSOJet's documentation does not say which claim it sends, so check it with a real account before turning it on.

## Data

- FARO keeps what the person wrote and nothing else. No location lookup, no tracking.
- Replying DELETE erases the messages, facts, matches and queued replies. The audit trail holds only case numbers, so it survives.
- Refusals are kept as hashes of two addresses, so that the "never ask again" rule survives an erase.
- Everything is erased after 30 days without activity.
- The public demo runs in a private room per visitor and has no path to real mail.

## What is left

- A person can say yes by mistake. In the simulation, that is the only way a family is told about a stranger with the same name.
- A family word can be shared too widely. An ex-partner may know it. The email that confirms the word says what it does and how to remove it (NO WORD).
- An abuser can write from a new address. The person would get a new question, and would still decide.
- Hashes of email addresses can be guessed by someone who holds the database and a list of addresses.
- Someone with full access to the server can rewrite the whole trail. The published hash is what gives them away.
