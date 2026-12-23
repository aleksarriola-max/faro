# What we measured

Everything here can be run again with the scripts in this repository. All people are made up.

**Does it tell the wrong family?** We simulate a town where we know who is who, with namesakes, spelling slips, missing ages, shelter lists and impostors. Three runs of 3,000 people:

| Assumption | Families told | Without a yes | About the wrong person | Reunited, of those who could be |
| --- | --- | --- | --- | --- |
| People answer correctly | 2,302 | 0 | 0 | 66% |
| 1% say yes to a stranger by mistake | 2,251 | 0 | 38 (1.7%) | 64% |
| Same, and 15% of names or ages are read wrong | 1,937 | 0 | 45 (2.3%) | 55% |

**What does that buy over a public list?** The same simulated town, searched by first name and surname in a shared list, the way people do it today. The list gets every detail FARO got.

| 9,000 simulated people | Public list | FARO |
| --- | --- | --- |
| Families who reach the right person, of 3,167 | 1,657 (52%) | **2,016 (64%)** |
| Families pointed to a stranger | 894 | **38** |
| Impostors who learn where someone is, of 301 | 120 | **1** |

When it happens, the family can answer "not them" and the search reopens. Most missed reunions come from a detail nobody gave or a question nobody answered. These are simulated decisions, not field results.

**What does a family word change?** A person who is found may have battery for one email, and then nobody answers FARO's question. If that email carries a word the family agreed on before, whoever knows it is told at once. Same town, same mistakes (1% careless yes):

| Families that have a word | None | Half | All |
| --- | --- | --- | --- |
| Reunited, of those who could be | 64% | 69% | **75%** |
| Questions sent | 7,672 | 6,839 | 5,568 |
| Told about the wrong person | 38 | 57 | 65 |
| Of them, a relative with the same name and the same word | 0 | 17 | 26 |
| Impostors told, of about 300 | 1 | 6 | 5 |

It brings more families together and it has a price: a father and son who share name and word can be mixed up. If FARO sees both, it asks. No simulated impostor knows a word; the ones who were told got a careless yes. The counts of impostors are too small to say if the difference is chance. The runs with a word draw slightly different people (3,197 possible reunions instead of 3,167), so compare the percentages.

**Does it understand real people?** Until December 23 every message in our tests was written by us. Then we ran FARO on messages that people sent in real disasters (Haiti 2010, Pakistan 2010, Sandy 2012), [published by Robert Munro](https://github.com/rmunro/disaster_response_messages) (CC BY 4.0) with personal data already removed. The reader we were proud of did badly, worse than our plain rules:

| 387 real messages, chosen at random | Our reader before | Plain rules | FARO at noon |
| --- | --- | --- | --- |
| Understood what the person wants | 188 (49%) | 280 (72%) | 316 (82%) |
| Pleas for help read as an offer of help, of 161 | 36 | 0 | 1 |
| Speaks of a death: held for a person, of 7 | 5 | 5 | 6 |

It had missed "people alive under the rubble" and read "we need food" as an offer.

Then we labelled 965 messages for what the person wants, and taught the reader again:

| 965 real messages | Morning | Afternoon |
| --- | --- | --- |
| Understood | 795 (82%) | **852 (88%; between 86 and 90)** |
| Pleas for help lost, of 376: read as something else, and FARO did not doubt | 28 | **5** |

Most of the 113 it reads wrong do no harm: it takes a question for a request. When there is one chance in ten that someone is asking for help, FARO now says it is not sure and a person looks early.

**Who is hurt, sick or trapped?** This is the mistake that costs most, so FARO now has three lanes: *in danger*, *maybe hurt* (FARO is not sure, says so, and a person reads it early) and the rest. We measured it on 1,030 real messages. In 70 of them someone was hurt, sick or trapped:

| 1,030 real messages, 70 people in danger | |
| --- | --- |
| Marked by FARO | **63 (90%; between 81 and 95)** |
| - in danger | 50 |
| - maybe hurt | 13 |
| Not marked | 7 |
| Messages the team reads first to find those 63 | 227 of 1,030 (22%) |
| Plain rules alone | 41 of 70 |

In the first sample of 387 there were 27 people in danger: 12 marked in the morning, 25 at noon. **We do not have 27 of 27, and we will not write that we do.** FARO could mark them all only by sending 69% of the mail to the top, and a list with everyone on it helps nobody. So the last step does not depend on guessing: every answer from FARO asks "Is someone hurt, sick or trapped? Reply URGENT", and that reply goes straight to the top. The 7 it did not mark would get that question too. We do not know how many would answer.

How we kept it honest: FARO learns only from the training and validation parts of the collection (1,085 labels of our own, plus the volunteers'). There were three test samples (387, 400 and 243). Each was labelled before running the reader on it, and we have not read its misses. The first two had already measured earlier versions, so the cleanest number is the third, measured once: 17 of 19. That version marked 64 of the 70. The present one, taught to read sayings and double meanings, marks 63. What this does not show: the messages are in English, many translated by volunteers; one of us gave the labels; nobody in the first sample looks for a person by name. The volunteers' own labels from 2010 count hunger as medical help; with those, the top lane has 43 of 76.

**Double meanings.** "I'm dying to hear from you" is not an emergency. "I'm fine, just stuck on the roof" is. We wrote four sets of messages like these in four languages, each with its right answers before running anything ([data/tricky.txt](../data/tricky.txt)): jokes, sarcasm, danger said by halves, misleading names, deaths told without the word. Sets A, B and C were opened and used to teach. Set D stayed sealed:

| | Set A, first time | Set D, sealed, first time |
| --- | --- | --- |
| Messages | 80 | 70 |
| With a mistake that could do harm | 30 (38%) | 15 (21%) |
| Hurt, sick or trapped: marked | 18 of 26 | 20 of 24 |
| Fine, and sent to the top by mistake | 14 of 54 | 5 of 46 |
| Deaths held for a person | 0 of 6 | 3 of 8 |

These are the hardest messages we could think of, and FARO still gets one in five wrong. Set C, sealed too, gave the same 15 of 70 before the last lessons: a reader this small has reached its ceiling here.

**An answer that only looks like a yes.** "Yes, I am afraid of him" was taken as a yes: FARO read "I am ..." as the person giving her name. That was the worst mistake of the day and it is fixed: a name counts only if it is the one FARO asked about. We wrote 120 answers with a double meaning ("sure, if you want me dead", "sí, cómo no"). In the 90 of sets B, C and D FARO told nobody without a clear yes. "No problem, tell her" was taken as a no; that is fixed for the usual forms, and 2 of 30 in set D still close the door by mistake.

Our own messages, 200 written one by one and kept out of training, and 60 harder ones:

| | Before | Now |
| --- | --- | --- |
| 200 messages: intent | 87.5% | 88.5% |
| 200 messages: health risks caught, false alarms | 36 of 38, 4 | 37 of 38, 6 |
| 60 harder ones: intent | 75% | 73% |
| 60 harder ones: health risks caught, false alarms | 11 of 11, 8 | 11 of 11, 6 |

Learning from real people cost a little on the messages we invented. We think that is the right trade.

The reader is [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) (MIT), which knows that "se le pusieron morados los labios" and "his lips went purple" mean the same, plus small heads we train on our synthetic messages. It runs inside the container, so no message leaves it.

**Can it be fooled?** `scripts/redteam.py` corrupts 200 correct readings in nine ways and sends 40 hostile emails on every change. No invented name, age, place or phone gets through, and no hostile email obtains a place or a phone. Two lies are only partly caught: a hidden emergency (2 of 38 pass) and a swap of the writer and the missing person (4 of 16).

**Does it keep its promises whatever people write?** The tests hold 60 random conversations of 120 steps each, with forged senders, half answers, erasures and attempts to command it. No place may leave without a yes, no forged address gets mail, no name enters the permanent record. We broke the code on purpose in three ways to check that these tests notice. They do.

## Languages

The reader never saw a training message in Portuguese or French. On 34 messages written before we touched any rule, it understood 33 and found all 6 people who were hurt or sick. The rules for yes, no, danger and death were then written for each language.

## Deaths and yeses

| Written before we changed the rule | Old rule | Now |
| --- | --- | --- |
| 38 answers that are not a plain yes, taken as a yes | 14 | 0 |
| 24 ways to say that someone died, missed | 17 | 0 |

The same authors wrote these lists and the rules, so real emails will be harder.

## Bad signal

On a slow phone line (400 kbit/s) the first page can be read in about 2 seconds, and FARO's question arrives about 3 seconds after sending. On 60 kbit/s it takes about 10 and 14 seconds. If the signal drops, the page tries again by itself.

## Many visitors at once

On a two-core machine, visitors who all play the whole scene in the same second:

| Visitors | All finished | Usual wait per step |
| --- | --- | --- |
| 20 | 20 | 0.2 s |
| 100 | 100 | 1 s |
| 300 | 300 | 3.6 s |
