# Scope

Lexa finds clauses in the supplier contracts of the group and answers questions about them. Sixty lawyers use it. Lexa and the group are fictional: this document only serves to test Mirador.

# Access

Lexa is reachable from the company network only, with the company account and a hardware key. Access is granted by the head of the legal department and reviewed every three months.

# Contracts and index

The index holds 18,000 contracts. Each extract carries the list of the people allowed to read the contract, and the search applies this list in the database before anything reaches the model. A test checks this rule every night with accounts that must see nothing.

Only the contract registry can write to the index. A contract enters the registry after two lawyers have signed it off. Text that is not visible on the page is removed when the file is read.

# Model

The model is hosted in our own cloud subscription. It has no tool: it receives extracts and returns text. The prompt contains no confidential information.

# Answers

The answer is displayed as plain text. Each sentence links to the clause it comes from, and a sentence without a source is removed before display. Lawyers check the clause before they use an answer: this is part of their written procedure.

# Logs

Questions are kept for thirty days, encrypted, without the name of the user. Two administrators can read them, and each access is recorded.

# Use and cost

A lawyer can ask 200 questions a day. The monthly budget is capped, and the service stops when the cap is reached.

# Software

Packages have fixed versions and are scanned at each build. The model file is signed, and its signature is checked at start.

# Known issue

The export button sends the answer and the extracts by email to the address typed by the lawyer. Any address is accepted, including addresses outside the group, and the message is not encrypted. Nobody is told when an export leaves the company.
