Transcript – Woodgrove servicing agent, workshop 1
Date: 2026-11-05 · Source: Microsoft Teams meeting transcript (excerpt)
Attendees: Lena Hoffmann (Head of Servicing), Raj Patel (Customer architect), Mia Chen (Identity lead), Marvin Buss

[00:04:12] Lena Hoffmann (Head of Servicing): Our agents live in Teams all day.
Customers never use this assistant; it's for the agents.

[00:12:40] Raj Patel (Customer architect): Approvals for payment actions must
remain in the existing banking portal. The assistant can deep-link there.

[00:16:05] Mia Chen (Identity lead): All agents sign in with Microsoft Entra ID,
and the core banking APIs accept OAuth tokens issued for the agent's identity.

[00:19:30] Raj Patel (Customer architect): The payments platform exposes REST
APIs for status. Address changes go through the CRM API.

[00:27:45] Raj Patel (Customer architect): Conversation transcripts must be kept
for 10 years for regulatory reasons.
