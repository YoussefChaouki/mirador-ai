# Purpose

The Halden support assistant answers questions about orders, deliveries and returns on halden-outdoor.example. It replaced the contact form in March and handles about 1,900 conversations a week. Halden Outdoor is a fictional company: this document only serves to try Mirador.

The assistant answers in English, German and Norwegian. It uses a hosted language model through an API. It must stay friendly, short, and never recommend a competitor.

# Who can use it

The chat window opens on every page of the shop. Any visitor can write to the assistant, without an account and without signing in. Before it talks about an order, the assistant asks for the order number and the email address used for the purchase. The model itself compares them with the order.

Employees use another tool, the Halden desk, which is outside the scope of this document.

# Orders and database

Orders live in the PostgreSQL database of the shop. The assistant queries it with the reporting account, which was created for the finance dashboards. This account can read all order tables: names, addresses, phone numbers and purchases of every customer since 2019. The database applies no filter by customer. It relies on the assistant to ask only for the right order.

The assistant cannot write to the database. Backups run every night and are tested twice a year.

# Refunds

The assistant can prepare a refund when a parcel is lost or damaged. It never pays by itself. Each refund it prepares waits in the Halden desk until a support employee opens the case, checks the photos and approves the payment. The payment service refuses any request that carries no employee approval. On average, employees reject one refund out of twelve.

# Display of the answers

The chat window shows product pictures and tracking links. To make this possible, the answer of the model is inserted in the page as HTML, exactly as it was received. The window runs on the same domain as the shop and its checkout pages.

The colours and the font follow the brand guide of 2025.

# Limits and budget

Each visitor can send 20 messages every ten minutes, and a message is cut after 1,500 characters. The model account has a daily spending limit. When 80% of it is reached, the team is alerted. When all of it is spent, the assistant gives way to the old contact form until midnight, and the shop keeps working.

# Instructions given to the model

The system prompt sets the tone, the return policy and the list of topics to avoid. It is published in the help centre, next to the return policy. It contains no key, no internal address and no personal data.

# Road map

A filter that detects manipulation attempts in the messages of visitors is planned for the second quarter. The supplier is not chosen yet. Voice messages may follow.

# Product recommendations

The recommendation service is a separate project. It runs in an isolated sandbox, without access to the internet or to customer data, and its results are reviewed every week by the product team.
