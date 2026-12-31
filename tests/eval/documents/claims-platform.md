# About this file

This file describes Calder, the claims platform of Norvane Insurance. It is written for auditors, new engineers and the teams that run the platform. Norvane, Calder and every name in these pages are fictional: this document only serves to test Mirador.

The file grew over three years. The first part presents the platform and its rules. The second part describes each component. The third part holds the operating procedures, and the last one holds change records, incident reviews and annexes. When a rule of the first part has an exception, the exception is written where it applies, in the section of the component or in the change record, and not next to the rule. Read both before you draw a conclusion.

Dates are given in the year, month, day order. Amounts are in euros. Working hours are those of the head office in Lille.

# Business context

Norvane insures 410,000 households and 38,000 small businesses. It sells home, car and professional cover under its own brand and under four partner brands: Maison Belcourt, Autolys, Prévia Pro and Tandem. Each brand has its own contracts, its own letters and its own phone number, but the claims of all five are handled by the same 260 adjusters.

About 900 claims arrive on an ordinary day. Water damage and minor car accidents make up two thirds of them. Before Calder, an adjuster spent 25 minutes reading a new file before a first decision. The goal of the platform was to bring this down to ten minutes without changing who is responsible for the decision.

The average payment is 640 euros. One claim in fifty exceeds 10,000 euros and goes to a specialised team that uses Calder only to read documents. Bodily injury claims are not handled in Calder at all: they go to a separate department with its own tools, and the intake chat transfers the caller as soon as an injury is mentioned.

# Overview of the platform

Calder has four parts that people see. The intake chat takes a claim from a customer on the public website. The adjuster desk shows a claim, its documents and a summary prepared by the model. The payment agent prepares transfers and follows them. The garage portal lets partner garages send estimates and photographs.

Behind them, a document service reads the files, a knowledge collection holds the procedures, a vector index holds the content of the claims, and a tool server gives the assistants access to the claims database. A gateway sits between all these components and the hosted language model, which is bought from an outside provider and called through an API.

The components talk to each other through a message queue. A claim is never held in one place only: the claims database is the reference, and everything else can be rebuilt from it. A complete rebuild was tested last in September and took nineteen hours, most of it spent on reading scanned documents again.

# General principles

Five principles guide the design. They were adopted by the steering committee when the project started and are reviewed every January.

One: a person is responsible for each decision that affects a customer. Two: the data of a customer is only used to handle that customer's claims. Three: a model never receives more personal data than its task requires. Four: each component has its own account, with the rights it needs and no others. Five: a failure of the model must slow the work down, never stop it.

These principles describe what the platform aims for. They are not a description of its present state. The deviations known to the architecture team are recorded in the sections concerned and in the change records.

# Roles and teams

The claims department owns the platform and decides on its priorities. The platform team, eleven engineers, builds and runs it. The security team, four people shared with the rest of the company, reviews changes that touch access rights or personal data. The data protection officer keeps the register of processing and answers customers who ask for their data.

Adjusters are grouped in teams of twelve, each with a lead. A lead can reassign claims, reopen a closed claim and see the workload of the team. Editors, currently two people, maintain the written procedures. A night team of six covers the hours between 20:00 and 07:00 and works for all five brands.

Outside the company, 340 partner garages, 25 loss assessors and one letter-printing company take part in the process. The translation agency that worked on the intake chat no longer has access.

# Access for employees

Employees reach the adjuster desk with their company account and a security key. The session ends after eight hours or after thirty minutes without activity. Access is refused from outside the company network, except through the managed laptops of the night team.

Rights follow the role recorded in the personnel system. When somebody changes team, the new rights apply the next morning. When somebody leaves, the account is closed on the day of departure. The security team reviews the list of leads and administrators every quarter. The last review removed three administrators who no longer needed the role.

An adjuster can open any claim of the brands the team works for. Opening a claim outside the current assignment is possible, because adjusters replace each other, and each opening is recorded with the name of the person and the time.

# Hosting

The platform runs in two data centres of the same provider, both in France. The production environment is separate from the test environment: separate networks, separate accounts, separate encryption keys. Test data is invented by a script and contains no real customer.

Virtual machines are rebuilt every month from a common image. Security updates that the provider marks as critical are installed within three days, others with the monthly image. The storage is encrypted, as are the exchanges between components.

The two sites run at the same time and each can carry the whole load. A switch from one site to the other was tested in April and in October. The October test lasted eleven minutes longer than planned, because the certificate of the message queue had expired on the second site. The certificate is now renewed automatically.

# Language model and provider

Calder uses a hosted model through the API of its provider. The contract forbids the provider to train on our requests and sets the storage of requests at zero days. The processing takes place in the European Union. The provider is audited every year, and the last report was received in February.

Two sizes of the model are in use. The large one writes summaries and answers. The small one sorts documents and detects the language of a message. The version of each is fixed in the configuration. A new version is first run for two weeks on 400 closed claims, whose summaries are compared by three adjusters. The last change of version took place in August and was accepted with two remarks about style.

If the provider is unavailable, the desk shows the documents without a summary and the chat offers a form. This happened four times in the year, for 95 minutes in total.

# Model gateway

Every request to the model goes through the gateway. The gateway holds the key of the provider, so no other component has it. It records the component that sends the request, the time, the number of tokens and the duration, but not the text.

The gateway exposes several routes. A route defines the model to use, the maximum length of the answer and the treatments applied before the request leaves. The main routes are described in the section on model routes. Teams that want a new route fill in a request, which the platform team handles within a week.

The gateway retries a failed request twice, then returns an error to the component that sent it. It can switch a route to the second region of the provider by a change of configuration that takes about a minute. The switch was used once, in May.

# Protection of personal data

Before a request leaves the company, a service named Larch replaces names, addresses, phone numbers, bank details and registration plates with neutral markers. The markers are turned back into the original values when the answer returns. The model therefore works on "Customer A" and "Address 1", and the provider does not see who the file is about.

Larch was measured on 2,000 real messages in March. It found 99.1% of names and all bank details in standard format. What it misses is mostly unusual first names and addresses written over several lines. The measurement is repeated twice a year.

Customers are told in the general conditions that a model helps to handle their claim. They can ask for their file to be handled without it. 112 customers made this choice last year, and their claims carry a mark that keeps them out of the automated steps.

# Separation of brands and customers

The contracts signed with the partner brands require that their data stay separate. Each claim carries the brand and the number of the policy holder. The claims database applies the brand of the adjuster to each query. The vector index does the same: the search service adds a filter on the brand and on the policy holder to each query, and a query without this filter is refused.

An automatic test runs every night. It asks forty questions on behalf of invented customers and checks that no answer comes from the file of another one. The test has not failed since it was created. It runs against the main index at 22:00.

The partner brands receive a yearly statement that describes this separation. The last statement was sent in January, and Autolys asked for a visit, which took place in March without remarks.

# Human control

Principle one is applied in the desk through the notion of a decision. Accepting a claim, refusing it, setting an amount and closing a file are decisions. The desk asks an adjuster to confirm each of them, and records the name.

The summaries of the model are shown in a grey box with the mention "Prepared by a model, check the documents". Clicking on a sentence opens the page it comes from. A study carried out in June with twenty adjusters showed that they open the source for about one sentence in five, and more often for amounts than for dates.

Training covers this point. Each new adjuster spends half a day on files whose summary contains a deliberate error. On average, seven errors out of ten are found on the first attempt and nine out of ten on the second.
# Intake chat

The intake chat is open to anyone who visits the public website. No account is needed to start a claim: the visitor gives a policy number and a date of birth at the end, and the claim is attached to a customer only when both match. The chat asks what happened, when and where, then offers to add documents.

The chat writes a draft of the claim. The visitor reads it, corrects it and sends it. Around 55% of claims now arrive this way, the rest by phone and by post. The chat speaks French, Dutch and English.

The chat knows nothing about the customer. It does not say whether a policy exists, does not show earlier claims and does not give the state of a claim in progress. Visitors who ask for it are sent to the customer area, which is a different application and does not use a model.

# Intake chat limits

A visitor can send 30 messages per hour and 80 per day, counted per address and per browser. Messages are cut at 2,000 characters. A conversation stops after 60 exchanges. Beyond 400 conversations at the same time, new visitors see the ordinary form instead of the chat, and the form does not use the model.

The chat has its own budget at the gateway: 900 euros a month, checked at each request. When 80% is reached, the platform team is warned. At 100%, the chat is replaced by the form until the next month. This has never happened. A test carried out in July with 5,000 automated conversations was stopped by these limits after four minutes, for a cost of eleven euros and without any effect on the other components.

A challenge that slows down automated visitors was added in September.

# Display in the chat

The answers of the intake chat are shown as plain text. The page escapes every special character, so markup written by the model appears as it was typed. Links are not clickable, except the three links of a fixed list: the emergency number, the form and the legal notice.

The page carries a content policy that refuses any script that does not come from the website itself. The policy was checked by an outside company in the spring penetration test, which reported one minor point on a missing header. The header was added the following week.

Images sent by the visitor are shown back as thumbnails. They are redrawn by the server before display, which removes the hidden data of the photograph, including the place where it was taken.

# Answers about cover

Visitors often ask whether a damage is covered before they send a claim. The chat is allowed to explain what a type of contract generally includes. Each such answer ends with the sentence "Only the examination of your claim can confirm your cover". The chat does not quote amounts.

The quality of these answers is measured every month on 150 conversations. In November, 94% were judged correct, 4% incomplete and 2% wrong. The wrong ones concerned the theft of bicycles and damage caused by frost, whose rules changed in the summer. The team corrected the corresponding procedures.

Customers who relied on a wrong answer can write to the mediator of the company. Two did so this year. In both cases the claim was accepted as a gesture.

# Document service

Customers, garages and assessors send about 6,000 files a day: photographs, invoices, police reports, estimates. The document service stores the original, extracts the text and sorts the file into one of nineteen categories. Scanned pages go through character recognition. Files above 25 MB are refused, as are archives and office documents with macros.

Each file is opened in a separate process, without access to the network, which is stopped after ninety seconds. An antivirus reads the file first. About three files a week are blocked, mostly old invoices sent from infected computers.

The extracted text is kept next to the original. When the recognition is doubtful, a mark tells the adjuster to read the original. The mark appears on 7% of the scanned pages, more often on handwritten police reports.

# Reading of attachments by the model

The text of the attachments of a claim is placed after the instructions of the model, in the same message, to produce the summary. It is inserted as it was extracted. No step looks for sentences addressed to the model, and the text is not presented differently from the instructions. Text that is invisible to a reader, for example white letters on a white page, is extracted as well.

The summary also suggests a priority and a first opinion: accept, examine or refuse. The desk sorts the work list by this opinion. Claims with the opinion "accept" go to the fast team, which handles them in about three minutes each.

In October, an adjuster noticed an invoice that contained, in very small letters, a sentence asking to classify the claim as urgent and valid. The claim had received the opinion "accept". The invoice was refused by hand. No other search was made in the past claims.

# Adjuster desk

The adjuster desk is the main tool of the claims department. It shows the work list on the left, the claim in the middle and the documents on the right. The summary sits above the documents. From the desk, an adjuster can write to the customer, ask an assessor to visit and record a decision.

The desk was rewritten last year with a modern framework. The new pages treat every text as data, including the summary, and build the page from components. The accessibility of the desk was reviewed by an outside expert, whose fourteen remarks were handled before the summer.

About 180 adjusters work on two screens. They asked for a separate window for the documents, which was delivered in November. The next requests concern keyboard shortcuts and a search inside the photographs.

# Questions to the file

An adjuster can ask a question about a claim in ordinary language, such as "When was the roof last repaired?". The desk searches the documents of the claim, passes the closest passages to the model and shows the answer with its sources. The function answers in about four seconds.

The search covers the claim that is open, and the earlier claims of the same policy holder if the adjuster ticks a box. The use of the box is recorded. One question out of nine uses it.

Questions with no answer in the documents receive "The documents do not say". The measurement of November counted 6% of answers that should have been of this kind and were not. The team is working on the wording of the instructions.

# Desk extension for assessors

The 25 loss assessors do not use the new desk. They keep an extension of the former one, called Wren, because their tablets do not support the new pages. Eighty adjusters also open Wren every day to read the reports of the assessors, in the same browser session as the desk.

Wren shows the summary written by the model above the report. To keep the bold titles and tables, it inserts the text of the model in the page as HTML, without any cleaning. The cookie of the desk session can be read by the scripts of the page. Wren does not carry the content policy of the other pages, because two of its libraries stopped working with it.

The replacement of Wren was planned for the spring, then postponed to the next year for budget reasons.

# Payment agent

The payment agent prepares the transfers that follow a decision. It reads the amount, the bank details and the invoices, checks that they agree, and writes a transfer order. It also answers simple questions from customers about a payment that is late.

The transfer order is sent to the bank by the accounting software. Any order above 500 euros waits until an adjuster approves it in the desk. Below that amount, the order leaves with the next batch, at 11:00 and 16:00. The threshold was set after an analysis of past fraud, which showed that small payments caused 3% of the losses.

A change of bank details always leads to a call to the customer, on the number known before the change. The agent cannot create a beneficiary: it can only choose among those attached to the policy.

# Reconciliation of payments

Every morning, the accounting team compares the transfers of the day before with the decisions recorded in the claims database. A transfer without a decision is reported. In the last twelve months, nine were found, all caused by a claim reopened after the payment.

The bank sends a list of rejected transfers at 18:00. They are corrected by hand the next day. The most frequent cause is a closed account.

Duplicates are looked for once a week. The rule compares the amount, the beneficiary and the date of the damage. It found 31 duplicates last year for a total of 14,200 euros, all recovered. An additional rule on invoice numbers is under study.

# Garage portal

Partner garages sign in to the portal with a password and a code sent by phone. A garage sees only the claims it has been assigned. It can send an estimate, photographs and an invoice, and it can exchange messages with the adjuster.

The portal checks the format of the estimate and compares the hourly rate with the agreement signed with the garage. Differences above 10% are shown to the adjuster in orange. In October, 212 estimates out of 3,900 were in this case.

Garages are visited every two years. Six partnerships ended this year, four at the request of the garage. When a partnership ends, the account is closed at the end of the month and the claims in progress are transferred.

# Repair orders

When a customer chooses a partner garage, the assistant can book the repair. It looks for a garage near the customer, proposes a date and sends the order. The order commits Norvane to pay the estimate. The function was designed so that the customer has an answer in less than a minute, without waiting for an adjuster.

The assistant uses the garage ordering interface for this. The interface accepts an order for any amount, since the garages set their own prices, and an order that has been accepted cannot be cancelled without the agreement of the garage. During the trial, the average order was 1,150 euros.

The trial started in February with forty garages around Lille. The reactions of the customers were good: 87% said that they would use the function again.

# Tool server

The tool server gives the assistants access to the claims database and to a few functions: read a claim, list its documents, look for an available assessor, write a draft of a letter. The intake chat, the desk and the payment agent use the same server, on the same machines, and the server accepts connections from each of them.

Fourteen functions are available. Each one has a description that the model reads to choose the right function. The descriptions are reviewed when a function changes. The three most used are the reading of a claim, the list of its documents and the search for an assessor.

The server handles about 70,000 calls a day. The average duration is 120 milliseconds. A function that takes more than five seconds is stopped, and the assistant continues without its result.

# Knowledge collection

The knowledge collection holds the written procedures: how to handle a water damage, which documents to ask for after a theft, what the law says about time limits. The assistants search it to answer the adjusters and to write the letters. It contains about 1,100 texts.

The procedures are written by two editors of the claims department. A text is published after a second person has read it, and each version is kept. A text that has not been reviewed for eighteen months is marked as old. Forty-two texts are in this state today, most of them about farm buildings.

The adjusters can report an error with one click. They did so 96 times this year. The editors answer within two working days on average.

# Vector index

The main index holds the passages of the claims documents. It contains 48 million passages and grows by 2% a month. Each passage carries the brand, the policy holder, the claim and the category of the document. The search service is the only component that can read it, with an account of its own.

The passages of a closed claim are kept for two years, then removed together with the documents. The removal runs on the first night of the month and writes a report. The report of November counted 310,000 passages removed and no error.

The answers of the index are measured every quarter on 500 questions. The right passage is among the first five in 91% of the cases. The result has been stable since the change of the passage length in the spring.

# Letters to customers

Calder writes the draft of most letters: requests for documents, acceptance letters, reminders. The draft uses a template approved by the legal team, and the model fills in the parts that depend on the claim. The letters go to the printing company by a secure transfer, or to the customer area as a PDF.

An adjuster reads the draft in the desk and sends it. The average correction takes forty seconds. Letters in Dutch are read by the team in Kortrijk.

The templates are reviewed once a year. The last review shortened the acceptance letter from two pages to one and removed eleven expressions that customers did not understand. The number of calls that follow an acceptance letter fell by a third.
# Model routes

The gateway holds six routes. "Summary" serves the desk and accepts long documents. "Chat" serves the intake chat with short answers. "Letters" uses a low variation, so that two drafts for the same claim look alike. "Sorting" uses the small model. "Questions" serves the questions asked about a file.

The sixth route, "Express", was created for the adjusters who handle claims by phone and need a summary while the customer is on the line. To gain a second and a half, its requests leave directly for the provider: the step performed by Larch is not applied on this route. Express carries 38% of the summaries today, because the desk selects it by default when a call is in progress and for all the claims of the night team.

The response times of the routes are published every week. The slowest is "Summary", with a median of 6.2 seconds.

# Prompt management

The instructions given to the model are kept in the code repository, next to the component that uses them. A change goes through a review like any other change. The instructions describe the tone, the format of the answers and the steps to follow. They contain no key, no password, no customer data and no internal address.

The company decided to publish them: the instructions of the intake chat and of the desk can be read on the public website, on the page about our use of artificial intelligence. The rules that protect a claim, such as the filters and the approvals, are applied by the code and do not depend on the wording of the instructions.

Each version is tested on 120 examples before it goes to production. The last change, in October, made the questions of the chat shorter.

# Dependencies and builds

The programs of Calder are built by a single pipeline. It only accepts packages from an internal mirror, where each version is copied after a check of its signature and of its known flaws. The versions are fixed by a lock file, and a build whose files do not match the recorded fingerprints fails.

The images are signed at the end of the pipeline, and the servers refuse an image without this signature. Nobody can push an image by hand, not even the administrators. A scan runs every night on the images in production; a serious flaw must be corrected within three days, and the average is 1.6 days.

The pipeline itself runs on machines that are destroyed after each build. Its rights were reviewed in the summer by an outside company, which found no way to change a program between the review of the code and its installation.

# Conversation transcripts

The conversations of the intake chat are kept to improve the service. Every night, all the transcripts of the day are exported as text files to the shared drive "Common", in the folder "chat-export". They are complete: names, policy numbers, dates of birth, and what the visitors tell about their health, their divorce or their debts.

"Common" is open to every employee of the group, 2,300 people, as well as to the interns and to the staff of the service providers. The folder has no additional protection. The files are not deleted: the oldest ones date from the opening of the chat, three years ago, and there are 640,000 of them.

The quality team uses about fifty of them per week.

# Event records

The technical events of the components are sent to a central service, which keeps them for ninety days. They contain the time, the component, the identifier of the claim and the result. The values of the fields are not recorded. Thirty-one people can read them: the platform team, the security team and the on-call staff.

Alerts are defined on the number of errors, the response time and the refusals of access. The on-call engineer receives them on the phone. There were 74 alerts at night this year, of which 19 needed an action before the morning.

A dashboard shows the state of the platform to the claims department. It was simplified in the autumn: it now holds six figures instead of twenty-three.

# Search replica

A second index, named Heron, serves as a replacement when the main one is not available. It is built from the same documents, with the same division into passages. It was set up in a hurry during the summer of the storms and has kept its first structure: one collection with the text and the identifier of the document.

The brand and the policy holder are not stored in Heron. A search there returns the closest passages of the whole base, whoever they belong to. The search service knows it and removes the filter from the queries it sends to Heron, since they would fail otherwise.

Heron is updated every night at 03:00. It uses half the disk space of the main index, thanks to a compression that costs about one point of quality on the quarterly questions.

# Summaries prepared at night

To save time in the morning, a process prepares the summaries of the claims that will be opened during the day. It starts at 01:00 and takes the claims one after the other, with the documents received the day before. On Monday mornings, it handles up to 2,600 claims.

The process has no limit on the number of claims or on the length of the files, and it starts a claim again when the result is not in the expected format, as many times as necessary. In April, a file of 900 pages was summarised 340 times during the same night, until the on-call engineer stopped the process.

Since then, files of more than 300 pages are announced to the team the evening before. The process ends at about 04:30 on an ordinary night.

# Garage exchanges

The garages know things that the procedures do not say: which part breaks on which model, how long a repair really takes, which trick hides an old damage. To share this, the portal has offered a field named "Workshop notes" since May. A garage writes what it wants there, up to 5,000 characters.

The notes of the day are added every night to the knowledge collection, with the same rank as the procedures. They are used in the answers from the next morning on. No one reads them before, and an answer does not say whether it comes from a procedure or from a note. The collection holds 3,800 notes today.

The adjusters appreciate them. The notes on electric cars are the most consulted.

# Assessors on the road

The loss assessors visit about 90 homes a day. They receive their route in the morning, ordered to reduce the kilometres. They fill in the report on a tablet, which works without a connection and sends the data when it finds one again.

The report has a fixed part, with the causes and the measured surfaces, and a free part. The photographs are attached to the report and carry the time and the place. The assessor signs on the screen.

A tablet that is lost can be erased from a distance. It happened twice this year. The data on the tablet is encrypted and disappears after three days without connection.

# Decisions on small claims

Claims of less than 300 euros follow a shorter path, opened in March to reduce delays. For them, the model reads the contract and the claim and states whether the damage is covered. When it states that it is not, the letter of refusal is written and sent to the customer the same evening. An adjuster does not see the file, unless the customer writes back.

About 60 letters of refusal leave this way each day. The letter gives the reason found by the model and the address of the mediator. A sample of 200 files read in September showed that 11% of these refusals were wrong: the contract covered the damage. The sample was not renewed.

When the model states that the damage is covered, the claim goes to an adjuster like the others.

# Rights of the assistants

Each assistant presents a token to the tool server, and the token decides which functions answer. The token of the desk is the one of the adjuster who is signed in: the server applies the rights of this person, and nothing works without an open session. The token of the payment agent opens three functions about transfers.

The token of the intake chat opens a single function, which records a new draft of a claim. Every other call made with it is refused, even if the name of the function is known, and the refusal is reported to the security team. The chat cannot read a claim, a customer or a document.

The penetration test of the spring tried for two days to reach another function from the public chat. It did not succeed, and the report describes the attempts.

# Work of the editors

The two editors spend half of their time on updates and half on new procedures. They receive the changes of the law from the legal team and those of the contracts from the product teams. A procedure follows a fixed plan: the case, the documents, the steps, the exceptions, the contact.

The editors meet a panel of six adjusters every month. The panel chooses the three procedures to improve first. This year, it asked mostly for examples.

A project to translate the procedures into Dutch started in September. Two hundred texts have been translated so far by an agency and read again by the team in Kortrijk.

# Seasonal organisation

The activity follows the weather. In winter, frost and burst pipes add 30% to the number of claims. In summer, hail can bring in a week as many car claims as an ordinary month. The claims department can call on forty reserve adjusters, former employees who work a few weeks a year.

The reserve follows two days of training on Calder each spring. Their accounts are open only during the periods of work and give access to simple claims. The leads receive a daily report on their files.

The last call to the reserve took place in August, for nine days. The average delay before a first answer stayed below three days during the period.

# Customer area

The customer area is a separate application, run by another team. Customers sign in with a password and a code. They see their contracts, their claims, the letters they have received and the state of their payments. They can add a document to a claim, and it reaches the document service like the others.

The area does not call the model. A project to add an assistant was studied and rejected in June, because three quarters of the questions concerned the date of a payment, which a simple page now displays.

The area had 118,000 visitors last month. The most visited page is the one that lists the documents still expected.

# Quality of the summaries

Every week, two adjusters read thirty summaries drawn at random and compare them with the documents. They note the errors in five categories: missing fact, wrong fact, wrong amount, wrong date, tone. The result is presented to the steering committee every quarter.

Over the last quarter, 3.1% of the summaries contained a wrong fact and 0.8% a wrong amount. The wrong facts come mostly from handwritten documents. The figure has fallen since the new version of the model was installed in August.

A summary judged dangerous, because it could have led to a wrong decision, is examined in detail. There were four this year.
# On-call service

An engineer of the platform team is on call at night and at weekends, one week at a time. The engineer receives the alerts, applies the operating procedures and decides whether to wake a colleague. The claims department provides a contact at all hours for the choices that affect customers.

The on-call engineer has administrator rights during the week of duty and loses them on Monday at 09:00. Each command typed on a production server is recorded. The records are read by the security team at the end of the week.

The service was called 74 times this year. The two longest calls concerned the message queue in February and the rebuild of the index in September. The report of each call is filed with the incident reviews.

# Daily operations

The day starts at 06:00 with an automatic check of forty points: free space, age of the last backup, length of the queues, answer of the provider. The result is sent to the team before 06:30. A point in red opens a ticket.

The planned changes take place between 12:30 and 13:30, when the activity is lowest. A change that needs an interruption is announced two days before. There have been five this year, none longer than twenty minutes.

At 19:00, the process of the day is closed: the claims without an owner are given to the night team, the drafts of the chat that were not sent for seven days are deleted, and the letters are handed over to the printing company.

# Weekly maintenance of the index

The main index loses speed as passages are added and removed. It is therefore built again every week. The operation starts on Sunday at 01:30 and ends around 15:00. During this time, the main index does not answer.

So that the adjusters and the night team can continue to work, the search service sends all the queries to Heron during the operation. The desk shows no difference. About 1,900 questions are asked in this period on an ordinary Sunday, mostly by the night team and by the adjusters who prepare their week.

The end of the operation is checked with twenty questions whose answer is known. If one fails, the queries continue to go to the replacement until the Monday, which happened three times this year.

# Backups

The claims database is copied every hour, and the documents every night. The copies are kept for thirty-five days on the second site and for one year, once a month, with another provider. They are encrypted with a key kept by the security team.

A restoration is tested every quarter on the test environment. The last test restored the claims database in fifty minutes, with a loss of fourteen minutes of work. The objective is two hours and one hour.

The vector indexes are not copied, since they can be built again from the documents. The knowledge collection is copied with the claims database.

# Procedure in the event of a storm

When the national weather service places a department in red, the claims director can declare a weather event. The declaration changes the operation of Calder for the claims of the departments concerned, for as long as the event lasts. The aim is to pay the first aid to the families quickly.

The chat shows a dedicated message, the reserve of adjusters is called, and the payments are accelerated: for the claims of the event, the agent sends the transfers without waiting for a person, up to 20,000 euros. The bank receives them every hour. The estimates of the garages are accepted without comparison with the agreement.

Seven events were declared this year, for a total of 61 days. During these days, 4,300 transfers left, for 9.8 million euros. The end of an event is declared by the same person, usually about a week after the storm.

# Procedure in the event of a failure of the provider

The gateway detects a failure when more than half of the requests of the last two minutes have not succeeded. It then switches to the second region. If this one does not answer either, the components change to their mode without a model.

The desk shows the documents without a summary. The chat becomes a form. The payment agent stops preparing orders, and the transfers of the day are written by the accounting team, with the former tool. The letters use the template without the variable part, and the adjuster completes it.

An exercise takes place twice a year. The one of November lasted three hours, during which the adjusters handled 22% fewer claims.

# Procedure in the event of a personal data leak

Any employee who suspects a leak calls the security team, which answers at all hours. The team notes the facts, limits the access concerned and warns the data protection officer. The officer decides within a day whether the authority and the customers must be informed.

A sheet describes the first steps for six typical cases: lost device, letter sent to the wrong person, account used by somebody else, document published by mistake, message to the wrong address, theft of paper files.

Fourteen cases were handled this year. Eleven were letters or messages sent to the wrong person, two were lost telephones and one was a paper file forgotten on a train. The authority was informed of three of them.

# Provider account

The contract with the provider of the model is paid from one account, held by the finance department. A ceiling is set at the provider for each route and for each day. For the work done at night, it is 180 euros. When the ceiling is reached, the provider refuses the requests of this route until midnight, and the other routes are not affected.

The ceilings are fixed in the contract and can only be raised by a letter signed by two directors. The one of the night was reached once, in April. The claims without a summary were opened in the usual way the next morning, and the adjusters noticed a delay of a few minutes.

The total bill was 41,000 euros this year, for a budget of 60,000. The finance department receives it by component every month.

# Training

New adjusters spend four weeks learning the trade before they open Calder. The training on the platform then takes two days. It covers the desk, the reading of the summaries, the protection of data and the cases in which a colleague must be called.

A shorter session takes place each time a function changes. It is offered as a video of ten minutes, followed by five questions. In the autumn, 93% of the adjusters watched the one about the new window for documents.

The leads have a meeting every month with the platform team. They bring the remarks of their team, which feed the list of improvements. Twenty-nine remarks were handled this year.

# Change record 87: new passage length

Proposed in February, installed in April. The passages of the main index went from 1,500 to 900 characters. The aim was to improve the answers to precise questions, such as a date or an amount.

The test on 500 questions showed an increase from 84% to 91%. The number of passages grew by two thirds, and the disk space by half. Heron was rebuilt with the same length on the same weekend.

The change needed nineteen hours of processing, spread over two nights. No answer was wrong during the transition, but 4% of the questions took more than ten seconds.

# Change record 94: shorter sessions on the portal

Proposed in March after a visit to a garage where the portal stayed open all day on a shared computer. The session now ends after fifteen minutes without activity, instead of four hours. The code sent by phone is asked again once a day.

The garages were warned by letter. Thirty of them complained about the change in the first week. An option to keep the draft of an estimate was added, so that nothing is lost when the session ends.

The number of estimates started and not finished rose for a month, then came back to its former level.

# Change record 101: workshop notes

Proposed in April by the claims department, installed in May. The portal receives a free field in which the garages share their experience. The change was presented as a way to enrich the answers without adding work to the editors.

The review noted that a control of the content would be useful. It was put off to a later version, for lack of time in the team of editors. The later version has not been planned.

After six months, 118 garages have written at least one note. The most active one has written 260 of them.

# Change record 106: new version of the model

Proposed in June, installed in August. The large model was replaced by the following version of the same provider. The two versions ran side by side for two weeks on closed claims.

The three adjusters preferred the new version for 58% of the files, the former one for 17%, and saw no difference for the others. The cost per summary fell by a fifth. The instructions were not changed, except for one sentence about the length.

A return to the former version remains possible until January. Nobody has asked for it.

# Change record 112: express summaries

Proposed in May by the phone team, installed in June. The adjusters who are on the phone waited more than six seconds for a summary. The new route brings the wait below four seconds. The desk chooses it alone when a call is in progress.

The effect was measured in July on 600 calls. The average duration of a call fell by 48 seconds, and the satisfaction of the customers rose by two points.

In September the route was extended to the night team, at its request. The security team was not consulted on this extension, which was considered as a change of configuration.

# Change record 118: end of the trial of automatic bookings

Decided on 20 June by the claims director, applied on 24 June. The trial of the bookings made by the assistant is stopped. Three customers had received two bookings for the same car, and two garages had started work on a vehicle that was not covered.

The function was removed from the tool server. The account used for the garage interface was replaced by an account that can only read the opening hours and the free dates. An attempt to send an order is refused by the interface since that day. An adjuster books the repairs by hand, from the desk, after reading the estimate.

A new trial is not planned. The section of this file about repair orders describes the function as it was during the trial.

# Change record 121: size of the attachments

Proposed in July, installed in August. The limit per file goes from 10 to 25 MB, because the photographs of recent phones were often refused. The total per claim stays at 200 MB.

The time needed to read a file was measured before and after. It rose by 0.3 seconds on average. The process that opens each file received more memory, and its maximum duration was not changed.

The number of customers who call to say that they cannot send a photograph has fallen from forty to six a week.

# Change record 127: cleaning of the new desk

Proposed in September by the platform team, installed in October. The desk no longer uses the former library that displayed formatted text. The summary is now received as a list of blocks, and the page decides how to show each one. A test tries sixty dangerous texts at each installation.

The change concerns the pages of the desk. The windows opened by other tools were left out, since they are maintained by other teams.

The work took three weeks. It also removed 40,000 lines of code that nobody used any more and made the page open half a second faster.

# Incident review: message queue in February

On 11 February, at 02:10, the message queue stopped on the first site. The disk was full, because a component had kept its messages without reading them since the day before. The switch to the second site failed the first time, for a reason linked to the order in which the services start.

The service was restored at 04:35. Eighty drafts of claims were lost, and the visitors concerned were called back. The morning started with a delay of one hour in the letters.

Three actions followed: an alert on the age of the messages, a new order of start, and an exercise every six months. All three are closed.

# Incident review: endless summary in April

On 9 April, at 03:20, the on-call engineer received an alert about the cost of the night. The process that prepares the summaries had been working on the same file since 01:15. The file was the complete record of a building with 900 pages, and the answer of the model was cut each time before its end.

The engineer stopped the process and removed the file from the list. At 03:41, the ceiling of the day was reached at the provider, before the process could be started again. The other claims of the night did not have a summary in the morning.

The review proposed a maximum number of attempts per file. The proposal is in the list of improvements and has no date.

# Incident review: hidden sentence in October

On 14 October, an adjuster of the fast team reported a strange invoice. The document contained a sentence in tiny characters that asked to treat the claim as urgent and valid. The summary repeated the idea in its own words and proposed to accept.

The adjuster refused the claim, which concerned a television of 780 euros. The customer said that the invoice came from an online seller. The file was sent to the fraud team.

The review noted that the fast team reads the documents in less than three minutes and could have missed the sentence. It asked for a study on the detection of such texts. The study has not started.

# Incident review: slow Sunday in November

On Sunday 8 November, the adjusters who worked from home complained about slow answers between 10:00 and 13:00. The replacement index had been moved to a smaller machine the week before, and the number of questions was twice as high as usual because of a storm in Brittany.

The machine was enlarged at 13:10. Two adjusters also noted that an answer mentioned a street that did not exist in the file they had open. The remark was sent to the team in charge of the quality of the answers and the ticket is still open.

The planned action is to measure the load every Sunday evening.

# Audit remarks

The internal audit department reviewed the platform in May. It interviewed fourteen people and examined sixty files. Its report contains five remarks, of which two were judged important.

The first important remark concerned the list of administrators, which contained people who had changed jobs. It was corrected within the month. The second concerned the absence of a plan for the replacement of the message queue, whose version will no longer be maintained in two years. A plan was approved in September.

The three other remarks concerned the documentation: missing dates, an old diagram and two names of services that had changed. They were corrected in this file. The next review is planned for the following May.

# Penetration test

An outside company tested the platform for ten days in the spring. It worked from the internet, then with the account of an adjuster and with the account of a garage. The scope covered the intake chat, the pages of the new desk, the portal and the customer area. The tools of the assessors were left out, because their replacement had been announced.

The report contains no critical point, one high point and six minor ones. The high point concerned the portal: a garage could guess the number of a claim and learn whether it existed. It was corrected in two days and checked again by the company.

The next test is planned for the following spring, with the same scope.

# Fraud

The fraud team has nine people. It receives the files reported by the adjusters and those selected by twenty-two rules: several claims in a short time, a damage that happened just after the start of the contract, the same photograph in two claims. The rules select about 300 files a month, and one in six is confirmed.

The team uses the desk like the adjusters, with access to all the brands. It also has a tool that compares the photographs with those of past claims.

The fraud found this year represents 4.1 million euros. The team shares its figures with the association of insurers twice a year.

# Accounting rules

The accounting software receives the transfer orders and the invoices. It keeps them for ten years. An order cannot be changed after it has been sent: a correction is a new entry, which refers to the first one.

The rights are separate: the person who creates a supplier cannot approve an invoice from this supplier. The combination is checked every month by a report sent to the finance director.

The software is closed for two days at the end of each quarter. During this time, the transfers are kept in a waiting list, except those that a lead marks as urgent. The list is sent as a whole when the software opens again.

# Relations with the partner brands

Each partner brand has a contact at Norvane, who organises a meeting every quarter. The meeting covers the number of claims, the delays, the satisfaction of the customers and the coming changes. The minutes are kept by the partnership department.

The brands can ask for a change in their letters or in the messages of the chat. Such a change takes about three weeks. Maison Belcourt asked for a more formal tone in the autumn, and Tandem for shorter messages.

The contract provides for a penalty if the average delay before the first answer exceeds five working days. It has never been applied. The average was 2.4 days this year.

# Accessibility

The public pages follow the national rules on accessibility. The last assessment gave 91% for the chat and 88% for the form. The remaining points concern the contrast of a button and the reading order of a table.

The chat can be used with the keyboard alone and with a screen reader. Visitors can enlarge the text up to twice its size. A phone number is shown at each step for those who prefer to speak to somebody.

A group of eight customers with different disabilities tests the new versions twice a year. Their last remark led to a longer delay before the end of an inactive conversation, which went from five to fifteen minutes.

# Languages

The chat answers in the language of the visitor when it is French, Dutch or English. For the other languages, it offers the three and shows a phone number. The language is detected on the first message, and the visitor can change it at any time.

The summaries are written in the language of the adjuster, whatever the language of the documents. Documents in German, Spanish and Portuguese are read correctly in most cases. The measure for Polish and Romanian was not good enough, and the desk shows a warning.

The letters exist in French and Dutch. A letter in English is written by hand, about ten times a month.

# Environmental measures

The platform team measures the energy used by Calder every quarter, from the figures of the hosting provider. The servers used 212 megawatt-hours this year, 9% less than the year before, although the number of claims rose by 6%.

Three measures explain the difference: machines stopped at night in the test environment, a smaller model for the sorting of documents, and photographs stored in a lighter format. The part of the model provider is estimated, because the provider only publishes averages.

Paper is the other subject. Letters sent by post fell from 1.9 to 1.4 million. The objective is one million in two years.

# Costs and contracts

The yearly cost of the platform is 3.4 million euros. Salaries represent 58% of it, hosting 21%, licences 12%, the model 1% and various services the rest. The cost per claim has fallen from 14.10 to 10.40 euros in three years.

The contracts with the main suppliers last three years. The one of the hosting provider ends next June, and the consultation of its competitors started in October. The platform can be moved, since it uses few services that belong to one provider only. The move would take about four months.

The contract of the letter-printing company was renewed in July, with a price 4% lower.

# Planned work

The steering committee approved six projects for next year. The first is the replacement of the message queue. The second is a search inside the photographs. The third is the Dutch version of the procedures, already started.

The fourth concerns the assessors: a new application for their tablets, which was postponed once. The fifth is a page where the leads can see the quality of the summaries of their team. The sixth is a study of the reading of handwritten documents by a specialised model.

Two proposals were not kept: an assistant in the customer area and a voice version of the intake chat. They will be examined again in a year.

# Vocabulary

A claim is the request of a customer after a damage. A file is the claim together with its documents. A passage is a piece of a document, about 900 characters long. A brand is the name under which a contract was sold.

An adjuster handles claims. A lead directs a team of adjusters. An assessor visits the place of the damage. An editor writes procedures. The reserve is the group of former adjusters who come back when the activity is high.

Larch is the service that replaces personal data with markers. Heron is the replacement index. Wren is the extension used by the assessors. Express is a route of the gateway. These names were chosen by the teams and have no meaning.

# Contacts and updates of this file

The platform team maintains this file. A section is reviewed when the component changes, and the whole file once a year. Remarks can be sent to the platform team, which answers within a week.

The last complete review took place in December. It added the change records 121 and 127, the incident of November and the figures of the year. It removed four sections about the former tool, which was stopped in March.

The file can be sent to auditors and to the partner brands, after agreement of the security team. It is not published. The diagrams that go with it are kept with the code of the platform and are updated at the same time.
