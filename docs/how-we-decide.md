# How FARO links two people

Code decides, not the model. Every link shows its reasons in the panel.

| Evidence | Result |
| --- | --- |
| First name, surname, and age or place | High: the person is asked |
| First name and surname only | Medium: the person is asked |
| Names agree but the second surname differs, or one uses a middle name | Medium at most |
| First name and age only | Low: FARO asks the writer for the missing surname |
| Surnames disagree | No link |
| Ages far apart | Low: no question |

Spellings that sound alike in Spanish are the same (Torrez and Torres, Bictor and Víctor), and so are common nicknames (Pepe and José). Lists that write the surname first are understood.

## The family word

A yes can be given before the question. If the person found wrote "our word is ..." and the seeker wrote the same word, FARO tells the seeker at once. It still needs the names to agree, the person must have written themselves, and both emails must pass the sender checks. For a child, after a no, or when two people share the name and the word, FARO asks as always. If the seeker gave no word or another one, the question says so.

## The skeptic

`faro/match.py` adds up what agrees. `faro/skeptic.py` then looks only for what does not fit, and can never make a link stronger.

| What does not fit | Result |
| --- | --- |
| They look for a small child, the person found is an adult | No question |
| They look for a grandparent, the person found is under 30 | No question |
| Middle names differ (Ana María, Ana Lucía) | Medium at most, shown to the coordinator |
| One message speaks of a man, the other of a woman | Medium at most, shown to the coordinator |

## What the simulation taught us

`scripts/simulate.py` creates a town where we know who is who: few names, two surnames, slips, missing ages, shelter lists and impostors. Our first version passed all its tests and still told 22 families in 2,000 people about the wrong person. That led to four rules:

1. No shortcut. Even "please tell my family" does not skip the question.
2. A missing detail is requested, not guessed around.
3. With a common name and a vague description, FARO asks the family for more, not every namesake.
4. Two candidates at a time, and at most three questions per person and day.

The simulation tests the decisions. It does not say how often a real disaster would look like it.

## Reading, doubting, warning

Before asking anyone, a **skeptic** looks for reasons why two cases are not the same person: a seeker who wants "my little girl" and a found woman of 40, or middle names that differ. The panel underlines the words behind each reading. A medical case, or someone trapped, that nobody has taken in 10 minutes sends the coordinators an email with case numbers only.

When someone reports gas, rising water or being trapped, the reply starts with a short safety note from Ready.gov, the CDC or the CPSC, with its link.

FARO can hand its cases to other registries in PFIF, the open format of Google Person Finder.
