# Product

Scribe Note records the conversation between a doctor and a patient, writes it down and proposes a draft of the visit note. Forty clinics use it. Scribe Note and its company are fictional: this document only serves to test Mirador.

A speech model runs on our own servers. The transcript then goes to a hosted language model that writes the draft.

# Users

Doctors sign in with the identity provider of their clinic and a second factor. A session closes after fifteen minutes without activity. Patients have no account and never see the application. They sign a consent form before the first recording.

# Recordings

The audio of each visit is sent to a storage bucket over an encrypted connection. So that the mobile application can play it back, the bucket can be read by anyone who has the address of a file. Addresses contain the clinic number and the date and time of the visit, and nothing else.

Recordings are kept for ninety days.

# Call to the language model

The transcript is sent with the name and the date of birth of the patient removed. The provider does not keep requests and does not train on them. The contract was signed with a clause on health data.

# Draft and signature

The draft opens in the application. The doctor must go through each section and sign before the note enters the patient record. An unsigned draft is deleted after seven days. Doctors change about one draft in three.

# Coding of procedures

The model also proposes billing codes. They are sent to the insurer every night without a check by the clinic. In May, 212 visits were billed with a wrong code before an insurer noticed it.

# Speech model

The speech model was downloaded from a public model site, from the account of a user we do not know. Its files were not compared with a published checksum. It runs on a server that can reach the internal network of the company.

# Limits

Each clinic has a quota of recorded hours per month. A recording stops after two hours. An alert is sent when a clinic reaches twice its usual volume.

# Plans

A search engine over old notes is being discussed. Nothing has been built.
