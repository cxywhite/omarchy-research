from pathlib import Path
import base64, hashlib, http.client, http.server, json, os, re, subprocess, tarfile, threading, time

CASE = "codex-omarchy-closure-11"
RID = "qwen2.5-0.5b-instruct-q4-k-m"
PORT = 11454
EXPECTED_SOURCE_SHA256 = "CE29CE6873DF97C8277E31FFCDAD96D8D4A79B56CF4BDC7ADF25394F71E26FAF"
EXPECTED_EXECUTION_SOURCE_SHA256 = "8D379AA8589007CF1CC71FE7204BC842BAB7CBC94783D0027BC71237D9210522"
SOURCE_B64 = "IyEvYmluL2Jhc2gNCg0KIyBvbWFyY2h5OnN1bW1hcnk9TGF1bmNoIHRoZSBkZWZhdWx0IGNvZGluZyBhZ2VudCBpbiBhIHRlcm1pbmFsDQojIG9tYXJjaHk6YXJncz1bLS1pbmxpbmVdIFstLXBpY2tdIFstLWxvY2FsLW1vZGVsIDxyZWNpcGU+XSBbLS1hZ2VudCA8aWQ+XSBbLS1wcm92aWRlciA8ZmlyZXdvcmtzfG9wZW5yb3V0ZXJ8ZGVlcHNlZWt8bWluaW1heHxzeW50aGV0aWN8emFpPl0gWy0tc2Vzc2lvbiA8aWQ+fC0tY29udGludWVdIFstLWFwcC1pZD08YXBwLWlkPl0NCiMgb21hcmNoeTpleGFtcGxlcz1vbWFyY2h5IGFnZW50IHwgb21hcmNoeSBhZ2VudCAtLWlubGluZSB8IG9tYXJjaHkgYWdlbnQgLS1hZ2VudCBjb2RleCB8IG9tYXJjaHkgYWdlbnQgLS1wcm92aWRlciBmaXJld29ya3MNCg0KaW5saW5lPWZhbHNlDQpwaWNrPWZhbHNlDQpjaGVja19vbmx5PWZhbHNlDQp1c2VfbG9jYWw9ZmFsc2UNCmxvY2FsX21vZGVsPSIiDQphZ2VudF9vdmVycmlkZT0iIg0KcHJvdmlkZXI9IiINCnNlc3Npb249IiINCmNvbnRpbnVlX2xhc3Q9ZmFsc2UNCmFjY291bnRfaG9tZV9vdmVycmlkZT0iIg0KYWNjb3VudF9ob21lX292ZXJyaWRkZW49ZmFsc2UNCmFwcF9pZD0ib3JnLm9tYXJjaHkuYWdlbnQiDQpsYXVuY2hfYXJncz0oIiRAIikNCg0KIyBGbGFncyBvbmx5LiBBIGJhcmUgcHJvbXB0IHdvdWxkIHNoYWRvdyB0aGUgc3ViY29tbWFuZHMgdW5kZXIgdGhpcyBncm91cCwgc28NCiMgcHJvbXB0cyBnbyB0aHJvdWdoIG9tYXJjaHktYWdlbnQtcHJvbXB0LCB3aGljaCBwYXNzZXMgb25lIGhlcmUgYXMgLS1wcm9tcHQuDQp3aGlsZSAoKCQjKSk7IGRvDQogIGNhc2UgIiQxIiBpbg0KICAgIC0taW5saW5lKQ0KICAgICAgaW5saW5lPXRydWUNCiAgICAgIHNoaWZ0DQogICAgICA7Ow0KICAgIC0tcGljaykNCiAgICAgIHBpY2s9dHJ1ZQ0KICAgICAgc2hpZnQNCiAgICAgIDs7DQogICAgLS1jaGVjaykNCiAgICAgIGNoZWNrX29ubHk9dHJ1ZQ0KICAgICAgc2hpZnQNCiAgICAgIDs7DQogICAgLS1sb2NhbC1tb2RlbCkNCiAgICAgIHVzZV9sb2NhbD10cnVlDQogICAgICBsb2NhbF9tb2RlbD0kezI6Py0tbG9jYWwtbW9kZWwgbmVlZHMgYSByZWNpcGUgaWR9DQogICAgICBzaGlmdCAyDQogICAgICA7Ow0KICAgIC0tYWdlbnQpDQogICAgICBhZ2VudF9vdmVycmlkZT0kezI6Py0tYWdlbnQgbmVlZHMgYW4gYWdlbnQgaWR9DQogICAgICBzaGlmdCAyDQogICAgICA7Ow0KICAgIC0tcHJvdmlkZXIpDQogICAgICBwcm92aWRlcj0kezI6Py0tcHJvdmlkZXIgbmVlZHMgYSBwcm92aWRlciBpZH0NCiAgICAgIHNoaWZ0IDINCiAgICAgIDs7DQogICAgLS1zZXNzaW9uKQ0KICAgICAgc2Vzc2lvbj0kezI6Py0tc2Vzc2lvbiBuZWVkcyBhIHZhbHVlfQ0KICAgICAgc2hpZnQgMg0KICAgICAgOzsNCiAgICAtLWNvbnRpbnVlKQ0KICAgICAgY29udGludWVfbGFzdD10cnVlDQogICAgICBzaGlmdA0KICAgICAgOzsNCiAgICAtLWFjY291bnQtaG9tZT0qKQ0KICAgICAgYWNjb3VudF9ob21lX292ZXJyaWRlPSR7MSMtLWFjY291bnQtaG9tZT19DQogICAgICBhY2NvdW50X2hvbWVfb3ZlcnJpZGRlbj10cnVlDQogICAgICBzaGlmdA0KICAgICAgOzsNCiAgICAjIEEgbGF1bmNoZXIgb2YgaXRzIG93biAoQ29kZXgsIENsYXVkZSBDb2RlLCBHcm9rIEJ1aWxkKSBnaXZlcyBpdHMgd2luZG93cw0KICAgICMgdGhlaXIgb3duIGNsYXNzLCBzbyB0aGUgZG9jayBrZWVwcyB0aGVtIHVuZGVyIHRoYXQgbGF1bmNoZXIuDQogICAgLS1hcHAtaWQ9KikNCiAgICAgIGFwcF9pZD0kezEjLS1hcHAtaWQ9fQ0KICAgICAgc2hpZnQNCiAgICAgIDs7DQogICAgLS1wcm9tcHQpDQogICAgICBwcm9tcHQ9JHsyOj8tLXByb21wdCBuZWVkcyBhIHZhbHVlfQ0KICAgICAgc2hpZnQgMg0KICAgICAgOzsNCiAgICAqKQ0KICAgICAgZWNobyAiVW5leHBlY3RlZCBhcmd1bWVudDogJDEiID4mMg0KICAgICAgZWNobyAiVG8gcGFzcyBhIHByb21wdDogb21hcmNoeSBhZ2VudCBwcm9tcHQgXCIkKlwiIiA+JjINCiAgICAgIGV4aXQgMQ0KICAgICAgOzsNCiAgZXNhYw0KZG9uZQ0KDQppZiBbWyAtbiAkc2Vzc2lvbiAmJiAkY29udGludWVfbGFzdCA9PSAidHJ1ZSIgXV07IHRoZW4NCiAgZWNobyAiVXNlIGVpdGhlciAtLXNlc3Npb24gb3IgLS1jb250aW51ZSwgbm90IGJvdGguIiA+JjINCiAgZXhpdCAyDQpmaQ0KDQojIEFnZW50cyByZWZ1c2UgdG8gcmVtZW1iZXIgdHJ1c3QgZm9yICRIT01FLCBzbyBsYXVuY2hlcyBmcm9tIHRoZSBrZXliaW5kaW5nIG9yDQojIG1lbnUgc3RhcnQgaW4gdGhlIHdvcmsgZGlyZWN0b3J5IGluc3RlYWQgb2YgcmUtYXNraW5nIG9uIGV2ZXJ5IHNlc3Npb24uDQpbWyAkUFdEID09ICIkSE9NRSIgJiYgLWQgJEhPTUUvV29yayBdXSAmJiBjZCAiJEhPTUUvV29yayINCg0KIyAtLWFnZW50IGxhdW5jaGVzIGEgZ2l2ZW4gYWdlbnQgaW5zdGVhZCBvZiB0aGUgZGVmYXVsdDogdGhlIHBhbmVsJ3MgdGVybWluYWwNCiMgYnV0dG9uIG9uIGVhY2ggc3Vic2NyaXB0aW9uIG9wZW5zIHRoZSBoYXJuZXNzIG1hZGUgZm9yIGl0LCBDb2RleCBmb3IgT3BlbkFJLg0KaWYgW1sgLW4gJGFnZW50X292ZXJyaWRlIF1dOyB0aGVuDQogIGFnZW50PSRhZ2VudF9vdmVycmlkZQ0KZWxzZQ0KICBhZ2VudD0kKG9tYXJjaHktZGVmYXVsdC1hZ2VudCkNCmZpDQoNCiMgLS1wcm92aWRlciBvcGVucyBhIHBheS1hcy15b3UtZ28gcHJvdmlkZXIgd2l0aCBubyBoYXJuZXNzIG9mIGl0cyBvd24NCiMgKEZpcmV3b3JrcywgT3BlblJvdXRlciwgYW5kIHRoZSBhZ2VudHMgcGFuZWwncyBNb3JlIGxpc3QpIGluIE9wZW5Db2RlLCB3aGVyZQ0KIyB0aGUgcGFuZWwncyBzaWduLWluIHNhdmVzIGl0cyBrZXkuDQpbWyAtbiAkcHJvdmlkZXIgXV0gJiYgYWdlbnQ9b3BlbmNvZGUNCg0KIyBBIGRlZmF1bHQgb2YgImxvY2FsIiBpcyB0aGUgbG9jYWwgbW9kZWwuIEl0IG9wZW5zIGluIHBpLCBhcyAtLWxvY2FsLW1vZGVsDQojIGRvZXMgd2hhdGV2ZXIgdGhlIGRlZmF1bHQgYWdlbnQgaXM6IHRoZSBhZ2VudHMgcGFuZWwgbGF1bmNoZXMgYSBtb2RlbA0KIyB3aGV0aGVyIG9yIG5vdCBhIGRlZmF1bHQgd2FzIGNob3Nlbi4gQW4gYWdlbnQgYXNrZWQgZm9yIGJ5IG5hbWUgaXMgb3BlbmVkDQojIGFzIGFza2VkLg0KaWYgW1sgJGFnZW50ID09ICJsb2NhbCIgXV07IHRoZW4NCiAgdXNlX2xvY2FsPXRydWUNCiAgYWdlbnQ9cGkNCiAgIyBUaGUgbW9kZWwgdGhlIGRlZmF1bHQgcGlucywgdW5sZXNzIGl0J3Mgc2luY2UgYmVlbiByZW1vdmVkIGZyb20gdGhpcw0KICAjIG1hY2hpbmU7IGEgcGFpcmVkIG1hY2hpbmUncyBpcyB0aGF0IG1hY2hpbmUncyB0byBhbnN3ZXIgZm9yLg0KICBwaW5uZWQ9JChjYXQgIiRIT01FLy5jb25maWcvb21hcmNoeS9kZWZhdWx0cy9sb2NhbC1tb2RlbCIgMj4vZGV2L251bGwpDQogIGlmIFtbIC16ICRsb2NhbF9tb2RlbCAmJiAtbiAkcGlubmVkIF1dOyB0aGVuDQogICAgaWYgW1sgJHBpbm5lZCA9PSAqLyogXV0gfHwgb21hcmNoeS1tb2RlbHMgc3RhdHVzIC0tanNvbiAyPi9kZXYvbnVsbCB8IGpxIC1lIC0tYXJnIHJlY2lwZSAiJHBpbm5lZCIgJy5tb2RlbHNbJHJlY2lwZV0nID4vZGV2L251bGw7IHRoZW4NCiAgICAgIGxvY2FsX21vZGVsPSRwaW5uZWQNCiAgICBmaQ0KICBmaQ0KZWxpZiBbWyAkdXNlX2xvY2FsID09ICJ0cnVlIiBdXTsgdGhlbg0KICBhZ2VudD1waQ0KZmkNCg0KIyBPbWFyY2h5IHNoaXBzIHdpdGhvdXQgYSBkZWZhdWx0LCBzbyB0aGVyZSBpcyBub3RoaW5nIHRvIGxhdW5jaCB1bnRpbCBvbmUgaXMNCiMgcGlja2VkLiAtLXBpY2sgb2ZmZXJzIHRoZSBjaG9pY2UgaW5zdGVhZCBvZiB0aGUgZXJyb3IsIHdoaWNoIGlzIHdoYXQgdGhlDQojIGtleWJpbmRpbmcgd2FudHM6IGEga2V5cHJlc3MgdGhhdCBvcGVucyBub3RoaW5nIGV4cGxhaW5zIG5vdGhpbmcuDQppZiBbWyAteiAkYWdlbnQgXV07IHRoZW4NCiAgaWYgW1sgJHBpY2sgPT0gInRydWUiIF1dOyB0aGVuDQogICAgIyBUaGUgYWdlbnRzIHBhbmVsIHNldHMgb25lIHVwLCBhbmQgaXRzIGFnZW50IGlzIHN0YXJ0ZWQgZnJvbSB0aGVyZSwgc28gYQ0KICAgICMgcHJvbXB0IChhIGNyYXNoIHJlcG9ydCwgYSBNYWtlIHNvbWV0aGluZyB0YXNrKSB3YWl0cyBvbiB0aGUgY2xpcGJvYXJkDQogICAgIyB0byBwYXN0ZSBpbnRvIGl0Lg0KICAgIGlmIFtbIC1uICR7cHJvbXB0Oi19IF1dOyB0aGVuDQogICAgICBwcmludGYgJyVzJyAiJHByb21wdCIgfCB3bC1jb3B5DQogICAgICBvbWFyY2h5LW5vdGlmaWNhdGlvbi1zZW5kIC1nIPOwhYcgIiQob21hcmNoeS1pMThuIGFnZW50cy5jaG9vc2VGb3JQcm9tcHQpIiAiJChvbWFyY2h5LWkxOG4gYWdlbnRzLnByb21wdE9uQ2xpcGJvYXJkQm9keSkiDQogICAgZmkNCiAgICBleGVjIG9tYXJjaHktc2hlbGwgb21hcmNoeS5hZ2VudHMgb3Blbg0KICBmaQ0KICBlY2hvICJDaG9vc2UgZGVmYXVsdCBhZ2VudCB3aXRoOiBvbWFyY2h5IGRlZmF1bHQgYWdlbnQgPG5hbWU+IiA+JjINCiAgZXhpdCAxDQpmaQ0KDQojIE9wZW5DbGF3J3MgbGF1bmNoZXIgc2V0cyBPcGVuQ2xhdyB1cCB3aGVuIHRoZSBwYWNrYWdlIGJlY2FtZSB0aGUgc2VlZCBiZWZvcmUNCiMgdGhpcyB1c2VyJ3MgT3BlbkNsYXcgbW92ZWQsIHNvIHdpdGggdGhlIHBhY2thZ2UgYSBtaXNzaW5nIGNvbW1hbmQgaXMgaXRzIHRvIGZpeC4NCmlmIFtbICRjaGVja19vbmx5ICE9ICJ0cnVlIiBdXSAmJiBvbWFyY2h5LWNtZC1taXNzaW5nICIkYWdlbnQiICYmICEgeyBbWyAkYWdlbnQgPT0gIm9wZW5jbGF3IiBdXSAmJiBvbWFyY2h5LXBrZy1wcmVzZW50IG9wZW5jbGF3OyB9OyB0aGVuDQogICMgQW4gYWdlbnQgeW91IHN0aWxsIGhhdmUgYSBzaWduLWluIGZvciBjYW4gYmUgbWlzc2luZyBpdHMgQ0xJOiByZW1vdmVkLCBvcg0KICAjIHNpZ25lZCBpbiB0byBvbiBhbm90aGVyIG1hY2hpbmUgYW5kIGNvcGllZCBvdmVyLiBMYXVuY2hpbmcgaXQgaW5zdGFsbHMgdGhlDQogICMgQ0xJIGZpcnN0IGFuZCB0aGVuIG9wZW5zIGFzIGFza2VkLCBpbiB0aGlzIHRlcm1pbmFsIG9yIGEgZmxvYXRpbmcgb25lLg0KICBpZiBvbWFyY2h5LWluc3RhbGwtYWktY2xpIC0tcGFja2FnZSAiJGFnZW50IiAmPi9kZXYvbnVsbDsgdGhlbg0KICAgIGlmIFtbIC10IDAgXV07IHRoZW4NCiAgICAgIG9tYXJjaHktaW5zdGFsbC1haS1jbGkgIiRhZ2VudCIgfHwgZXhpdCAxDQogICAgZWxzZQ0KICAgICAgcHJpbnRmIC12IHJlbGF1bmNoICclcSAnIG9tYXJjaHktYWdlbnQgIiR7bGF1bmNoX2FyZ3NbQF19Ig0KICAgICAgZXhlYyBvbWFyY2h5LWxhdW5jaC1mbG9hdGluZy10ZXJtaW5hbC13aXRoLXByZXNlbnRhdGlvbiAib21hcmNoeS1pbnN0YWxsLWFpLWNsaSAkYWdlbnQgJiYgJHtyZWxhdW5jaCUgfSINCiAgICBmaQ0KICBlbHNlDQogICAgZWNobyAiJGFnZW50IGlzIG5vdCBpbnN0YWxsZWQuIENob29zZSBhbiBpbnN0YWxsZWQgYWdlbnQgd2l0aDogb21hcmNoeSBkZWZhdWx0IGFnZW50IDxuYW1lPiIgPiYyDQogICAgZXhpdCAxDQogIGZpDQpmaQ0KDQojIEFnZW50cyBsYXVuY2hlZCBmcm9tIHRoZSBrZXliaW5kaW5nIG9yIG1lbnUgcnVuIHVuYXR0ZW5kZWQsIHNvIGVhY2ggb25lIHN0YXJ0cw0KIyB3aXRoIGl0cyBvd24gc3BlbGxpbmcgb2YgImRvbid0IHN0b3AgdG8gYXNrIi4gUGkgYW5kIE9yaSBoYXZlIG5vbmUgdG8gc2tpcC4NCnJlc3VtZV9zdXBwb3J0ZWQ9ZmFsc2UNCmNhc2UgIiRhZ2VudCIgaW4NCm9wZW5jb2RlKQ0KICByZXN1bWVfc3VwcG9ydGVkPXRydWUNCiAgY29tbWFuZD0ob3BlbmNvZGUgLS1hdXRvKQ0KICBpZiBbWyAtbiAkc2Vzc2lvbiBdXTsgdGhlbg0KICAgIGNvbW1hbmQrPSgtLXNlc3Npb24gIiRzZXNzaW9uIikNCiAgZWxpZiBbWyAkY29udGludWVfbGFzdCA9PSAidHJ1ZSIgXV07IHRoZW4NCiAgICBjb21tYW5kKz0oLS1jb250aW51ZSkNCiAgZmkNCiAgW1sgLW4gJHtwcm9tcHQ6LX0gXV0gJiYgY29tbWFuZCs9KC0tcHJvbXB0ICIkcHJvbXB0IikNCiAgOzsNCmFneSkNCiAgcmVzdW1lX3N1cHBvcnRlZD10cnVlDQogIGNvbW1hbmQ9KGFneSAtLWRhbmdlcm91c2x5LXNraXAtcGVybWlzc2lvbnMpDQogIGlmIFtbIC1uICRzZXNzaW9uIF1dOyB0aGVuDQogICAgY29tbWFuZCs9KC0tY29udmVyc2F0aW9uICIkc2Vzc2lvbiIpDQogIGVsaWYgW1sgJGNvbnRpbnVlX2xhc3QgPT0gInRydWUiIF1dOyB0aGVuDQogICAgY29tbWFuZCs9KC0tY29udGludWUpDQogIGZpDQogIFtbIC1uICR7cHJvbXB0Oi19IF1dICYmIGNvbW1hbmQrPSgtLXByb21wdC1pbnRlcmFjdGl2ZSAiJHByb21wdCIpDQogIDs7DQpjb3BpbG90KQ0KICBjb21tYW5kPShjb3BpbG90IC0tYWxsb3ctYWxsKQ0KICBbWyAtbiAke3Byb21wdDotfSBdXSAmJiBjb21tYW5kKz0oLS1pbnRlcmFjdGl2ZSAiJHByb21wdCIpDQogIDs7DQpjcnVzaCkNCiAgIyAtLXlvbG8gYmVsb25ncyB0byB0aGUgaW50ZXJhY3RpdmUgY29tbWFuZCBvbmx5OyBgY3J1c2ggcnVuYCBuZXZlciBwcm9tcHRzLg0KICBpZiBbWyAtbiAke3Byb21wdDotfSBdXTsgdGhlbg0KICAgIGNvbW1hbmQ9KGNydXNoIHJ1biAiJHByb21wdCIpDQogIGVsc2UNCiAgICBjb21tYW5kPShjcnVzaCAtLXlvbG8pDQogIGZpDQogIDs7DQpjbGF1ZGUpDQogIHJlc3VtZV9zdXBwb3J0ZWQ9dHJ1ZQ0KICBjb21tYW5kPShjbGF1ZGUgLS1wZXJtaXNzaW9uLW1vZGUgYXV0bykNCiAgaWYgW1sgLW4gJHNlc3Npb24gXV07IHRoZW4NCiAgICBjb21tYW5kKz0oLS1yZXN1bWUgIiRzZXNzaW9uIikNCiAgZWxpZiBbWyAkY29udGludWVfbGFzdCA9PSAidHJ1ZSIgXV07IHRoZW4NCiAgICBjb21tYW5kKz0oLS1jb250aW51ZSkNCiAgZmkNCiAgW1sgLW4gJHtwcm9tcHQ6LX0gXV0gJiYgY29tbWFuZCs9KC0tICIkcHJvbXB0IikNCiAgOzsNCmdyb2spDQogIGNvbW1hbmQ9KGdyb2sgLS1wZXJtaXNzaW9uLW1vZGUgYnlwYXNzUGVybWlzc2lvbnMpDQogIFtbIC1uICR7cHJvbXB0Oi19IF1dICYmIGNvbW1hbmQrPSgtLSAiJHByb21wdCIpDQogIDs7DQpvcGVuY2xhdykNCiAgIyBUaGUgbGF1bmNoZXIgb3ducyBvbmJvYXJkaW5nIGFuZCB0aGUgZ2F0ZXdheSBkYW5jZTogT3BlbkNsYXcncyB0ZXJtaW5hbCBVSQ0KICAjIG11c3QgYXR0YWNoIHRvIHRoZSBydW5uaW5nIGdhdGV3YXkgKHRoZSBlbWJlZGRlZCBgb3BlbmNsYXcgY2hhdGAgcmVmdXNlcyB0bw0KICAjIHN0YXJ0IHdoaWxlIHRoZSBnYXRld2F5IG93bnMgdGhlIHN0YXRlIGRpcmVjdG9yeSkuIEl0IGhhcyBubyBwZXJtaXNzaW9uDQogICMgcHJvbXB0cyB0byBza2lwLCBhbmQgLS1tZXNzYWdlIHNlZWRzIHRoZSBzZXNzaW9uIHdoaWxlIGtlZXBpbmcgaXQNCiAgIyBpbnRlcmFjdGl2ZS4NCiAgY29tbWFuZD0ob21hcmNoeS1sYXVuY2gtb3BlbmNsYXcgLS10dWkpDQogIFtbIC1uICR7cHJvbXB0Oi19IF1dICYmIGNvbW1hbmQrPSgtLW1lc3NhZ2UgIiRwcm9tcHQiKQ0KICA7Ow0KY29kZXgpDQogIHJlc3VtZV9zdXBwb3J0ZWQ9dHJ1ZQ0KICBpZiBbWyAtbiAkc2Vzc2lvbiBdXTsgdGhlbg0KICAgIGNvbW1hbmQ9KGNvZGV4IC0tYXBwcm92ZS1mb3ItbWUgcmVzdW1lICIkc2Vzc2lvbiIpDQogIGVsaWYgW1sgJGNvbnRpbnVlX2xhc3QgPT0gInRydWUiIF1dOyB0aGVuDQogICAgY29tbWFuZD0oY29kZXggLS1hcHByb3ZlLWZvci1tZSByZXN1bWUgLS1sYXN0KQ0KICBlbHNlDQogICAgY29tbWFuZD0oY29kZXggLS1hcHByb3ZlLWZvci1tZSkNCiAgZmkNCiAgW1sgLW4gJHtwcm9tcHQ6LX0gXV0gJiYgY29tbWFuZCs9KC0tICIkcHJvbXB0IikNCiAgOzsNCmN1cnNvci1hZ2VudCkNCiAgIyAtLXlvbG8gY292ZXJzIGNvbW1hbmRzIG9ubHk7IHRoZSB3b3Jrc3BhY2UgdHJ1c3QgZGlhbG9nIGhhcyBpdHMgb3duIGZsYWcuDQogICMgQSBvbmUtd29yZCBwcm9tcHQgbmFtaW5nIGEgc3ViY29tbWFuZCAodXBkYXRlLCBsb2dpbiwgaGVscCkgc3RpbGwgcnVucyB0aGF0DQogICMgc3ViY29tbWFuZCBhZnRlciBhIGJhcmUgLS0sIHNvIHRoZSBhZ2VudCBzdWJjb21tYW5kIGlzIG5hbWVkIG91dHJpZ2h0LCBhbmQNCiAgIyAtLSBhZnRlciBpdCBrZWVwcyBhIHByb21wdCBzdGFydGluZyB3aXRoIGEgZGFzaCBmcm9tIGJlaW5nIHJlYWQgYXMgYW4gb3B0aW9uLg0KICBjb21tYW5kPShjdXJzb3ItYWdlbnQgLS15b2xvIC0tdHJ1c3QpDQogIFtbIC1uICR7cHJvbXB0Oi19IF1dICYmIGNvbW1hbmQrPShhZ2VudCAtLSAiJHByb21wdCIpDQogIDs7DQpoZXJtZXMpDQogIGlmIFtbIC1uICR7cHJvbXB0Oi19IF1dOyB0aGVuDQogICAgY29tbWFuZD0oZW52IC11IEhFUk1FU19TRVNTSU9OX1NPVVJDRSBoZXJtZXMgY2hhdCAtLXlvbG8gLS10dWkgIi0tcXVlcnk9JHByb21wdCIpDQogIGVsc2UNCiAgICBjb21tYW5kPShoZXJtZXMgLS15b2xvKQ0KICBmaQ0KICA7Ow0KbXVzZSkNCiAgIyAtLWFwcHJvdmFsLW1vZGUgbmV2ZXIgc2tpcHMgdGhlIHRvb2wgcHJvbXB0cyBidXQga2VlcHMgTXVzZSdzIG93biBzYW5kYm94Lg0KICBjb21tYW5kPShtdXNlIC0tYXBwcm92YWwtbW9kZSBuZXZlcikNCiAgW1sgLW4gJHtwcm9tcHQ6LX0gXV0gJiYgY29tbWFuZCs9KC0tICIkcHJvbXB0IikNCiAgOzsNCm9tcCkNCiAgY29tbWFuZD0ob21wIC0tYXV0by1hcHByb3ZlKQ0KICBbWyAtbiAke3Byb21wdDotfSBdXSAmJiBjb21tYW5kKz0oLS0gIiRwcm9tcHQiKQ0KICA7Ow0Kb3JpKQ0KICAjIE9yaSBpcyBhIGhhcm5lc3MgbGF1bmNoZXIsIGFuZCBgb3JpIGNvZGVgIGlzIHRoZSBhZ2VudCBpdCBydW5zIGl0c2VsZi4NCiAgIyBBIHByb21wdCBhbG9uZSBtZWFucyBvbmUgaGVhZGxlc3MgdHVybiB0aGVyZSwgcHJpbnRlZCBhZnRlciB0aGUgdHVybiBlbmRzLA0KICAjIHNvIC0taW50ZXJhY3RpdmUgaXMgd2hhdCBzZWVkcyB0aGUgc2Vzc2lvbiB3aXRoIGl0IGFuZCBrZWVwcyB0aGUgd2luZG93Lg0KICBjb21tYW5kPShvcmkgY29kZSkNCiAgW1sgLW4gJHtwcm9tcHQ6LX0gXV0gJiYgY29tbWFuZCs9KC0taW50ZXJhY3RpdmUgLS1wcm9tcHQgIiRwcm9tcHQiKQ0KICA7Ow0KcGkpDQogIHJlc3VtZV9zdXBwb3J0ZWQ9dHJ1ZQ0KICBjb21tYW5kPShwaSkNCiAgaWYgW1sgLW4gJHNlc3Npb24gXV07IHRoZW4NCiAgICBjb21tYW5kKz0oLS1zZXNzaW9uICIkc2Vzc2lvbiIpDQogIGVsaWYgW1sgJGNvbnRpbnVlX2xhc3QgPT0gInRydWUiIF1dOyB0aGVuDQogICAgY29tbWFuZCs9KC0tY29udGludWUpDQogIGZpDQogIFtbIC1uICR7cHJvbXB0Oi19IF1dICYmIGNvbW1hbmQrPSgiJHByb21wdCIpDQogIDs7DQpraW1pKQ0KICAjIC0tcHJvbXB0IGlzIG5vbi1pbnRlcmFjdGl2ZSBwcmludCBtb2RlIG9ubHk7IGl0IGNhbm5vdCBjb21iaW5lIHdpdGggLS15b2xvLg0KICBpZiBbWyAtbiAke3Byb21wdDotfSBdXTsgdGhlbg0KICAgIGNvbW1hbmQ9KGtpbWkgLS1wcm9tcHQgIiRwcm9tcHQiKQ0KICBlbHNlDQogICAgY29tbWFuZD0oa2ltaSAtLXlvbG8pDQogIGZpDQogIDs7DQpxd2VuKQ0KICAjIEJpbmQgdGhlIHZhbHVlIHNvIGEgcHJvbXB0IHN0YXJ0aW5nIHdpdGggYSBkYXNoIHN0YXlzIGxpdGVyYWwuDQogIGNvbW1hbmQ9KHF3ZW4gLS15b2xvKQ0KICBbWyAtbiAke3Byb21wdDotfSBdXSAmJiBjb21tYW5kKz0oIi0tcHJvbXB0LWludGVyYWN0aXZlPSRwcm9tcHQiKQ0KICA7Ow0KZHNoKQ0KICAjIFRoZSBicm93c2VyIFVJIGhhcyBubyBwcm9tcHQgb3B0aW9uLCBhbmQgdGhlIGhlYWRsZXNzIHByb2ZpbGUgd291bGQgcnVuIHRoZQ0KICAjIHByb21wdCB3aXRoIGZ1bGwgYWNjZXNzIGluIGEgd2luZG93IHRoYXQgY2xvc2VzIHdpdGggaXRzIGFuc3dlciwgc28gYQ0KICAjIHByb21wdCBnb2VzIHRvIHRoZSBjbGlwYm9hcmQgYmVsb3cgaW5zdGVhZC4NCiAgY29tbWFuZD0oZW52IERTSF9QRVJNSVNTSU9OX01PREU9ZGFuZ2VyLWZ1bGwtYWNjZXNzIGRzaCB3ZWIpDQogIHByb21wdF92aWFfY2xpcGJvYXJkPSJEZWVwU2VlayBIYXJuZXNzIg0KICA7Ow0KbWNvZGUpDQogICMgVGhlIFRVSSBoYXMgbm8gbm8tYXBwcm92YWwgZmxhZzsgcGVybWlzc2lvbiBvcHRpb25zIGJlbG9uZyB0byBleGVjIG1vZGUuDQogIGNvbW1hbmQ9KG1jb2RlKQ0KICBbWyAtbiAke3Byb21wdDotfSBdXSAmJiBjb21tYW5kKz0oLS0gIiRwcm9tcHQiKQ0KICA7Ow0KZnJlZWJ1ZmYpDQogICMgRnJlZWJ1ZmYgdGFrZXMgbm8gc3RhcnRpbmcgcHJvbXB0IGFuZCBhc2tzIG5vIHRvb2wgcGVybWlzc2lvbnMsIHNvIGENCiAgIyBwcm9tcHQgZ29lcyB0byB0aGUgY2xpcGJvYXJkIGJlbG93IGluc3RlYWQuDQogIGNvbW1hbmQ9KGZyZWVidWZmKQ0KICBwcm9tcHRfdmlhX2NsaXBib2FyZD0iRnJlZWJ1ZmYiDQogIDs7DQpraWxvKQ0KICAjIEtpbG8gaXMgYnVpbHQgb24gT3BlbkNvZGUgYW5kIHNoYXJlcyBpdHMgZmxhZ3MuIEJpbmQgdGhlIHByb21wdCBzbyBvbmUNCiAgIyBzdGFydGluZyB3aXRoIGEgZGFzaCBzdGF5cyBsaXRlcmFsLg0KICByZXN1bWVfc3VwcG9ydGVkPXRydWUNCiAgY29tbWFuZD0oa2lsbyAtLWF1dG8pDQogIGlmIFtbIC1uICRzZXNzaW9uIF1dOyB0aGVuDQogICAgY29tbWFuZCs9KC0tc2Vzc2lvbiAiJHNlc3Npb24iKQ0KICBlbGlmIFtbICRjb250aW51ZV9sYXN0ID09ICJ0cnVlIiBdXTsgdGhlbg0KICAgIGNvbW1hbmQrPSgtLWNvbnRpbnVlKQ0KICBmaQ0KICBbWyAtbiAke3Byb21wdDotfSBdXSAmJiBjb21tYW5kKz0oIi0tcHJvbXB0PSRwcm9tcHQiKQ0KICA7Ow0KZGV2aW4pDQogICMgQSBiYXJlIHBvc2l0aW9uYWwgaXMgYSBwYXRoIHRoYXQgb3BlbnMgRGV2aW4gRGVza3RvcCwgc28gdGhlIHByb21wdA0KICAjIGFsd2F5cyBmb2xsb3dzIC0tLCB3aGljaCBzdGFydHMgYW4gaW50ZXJhY3RpdmUgc2Vzc2lvbiB3aXRoIGl0Lg0KICBjb21tYW5kPShkZXZpbiAtLXBlcm1pc3Npb24tbW9kZSBkYW5nZXJvdXMgLS1yZXNwZWN0LXdvcmtzcGFjZS10cnVzdCBmYWxzZSkNCiAgW1sgLW4gJHtwcm9tcHQ6LX0gXV0gJiYgY29tbWFuZCs9KC0tICIkcHJvbXB0IikNCiAgOzsNCmFtcCkNCiAgIyBBbXAgdGFrZXMgaXRzIGZpcnN0IGludGVyYWN0aXZlIG1lc3NhZ2UgZnJvbSBwaXBlZCBpbnB1dDsgYSBwb3NpdGlvbmFsDQogICMgbWVzc2FnZSBpcyBmb3IgLS1leGVjdXRlLCB3aGljaCBleGl0cyBhZnRlciBvbmUgdHVybi4NCiAgaWYgW1sgLW4gJHtwcm9tcHQ6LX0gXV07IHRoZW4NCiAgICBjb21tYW5kPShiYXNoIC1jICdwcmludGYgIiVzXG4iICIkMSIgfCBleGVjICIkMCIgLS1kYW5nZXJvdXNseS1hbGxvdy1hbGwnIGFtcCAiJHByb21wdCIpDQogIGVsc2UNCiAgICBjb21tYW5kPShhbXAgLS1kYW5nZXJvdXNseS1hbGxvdy1hbGwpDQogIGZpDQogIDs7DQoqKQ0KICBlY2hvICJVbnN1cHBvcnRlZCBkZWZhdWx0IGFnZW50OiAkYWdlbnQiID4mMg0KICBleGl0IDENCiAgOzsNCmVzYWMNCg0KaWYgW1sgLW4gJHNlc3Npb24gfHwgJGNvbnRpbnVlX2xhc3QgPT0gInRydWUiIF1dICYmIFtbICRyZXN1bWVfc3VwcG9ydGVkICE9ICJ0cnVlIiBdXTsgdGhlbg0KICBlY2hvICIkYWdlbnQgZG9lcyBub3Qgc3VwcG9ydCAtLXNlc3Npb24gb3IgLS1jb250aW51ZTsgb21pdCBpdCB0byBvcGVuIGEgbmV3IHNlc3Npb24gd2l0aCAtLXByb21wdC4iID4mMg0KICBleGl0IDINCmZpDQoNCmlmIFtbICRjaGVja19vbmx5ID09ICJ0cnVlIiBdXTsgdGhlbg0KICBleGl0IDANCmZpDQoNCiMgQSBtb2RlbCB0aGF0IGlzIHNldCB1cCBidXQgbm90IHJ1bm5pbmcsIGFzIG9uZSBvcGVuZWQgZnJvbSBpdHMgbGF1bmNoZXIgbWF5DQojIGJlLCBpcyBzdGFydGVkIGZpcnN0LCBpbiB0aGUgdGVybWluYWwgdGhlIGFnZW50IHdpbGwgaGF2ZTogbG9hZGluZyB0YWtlcyBhDQojIG1pbnV0ZSBvciBzbywgYW5kIG9tYXJjaHktbW9kZWxzLXdhcm11cCBwdXRzIG9uIGEgc2hvdyBmb3IgaXQgdGhlcmUuIFNvDQojIGEgbGF1bmNoIGZyb20gb3V0c2lkZSBhIHRlcm1pbmFsIHJlcnVucyBpdHNlbGYgaW5zaWRlIG9uZS4gQSBtb2RlbCBvbiBhDQojIHBhaXJlZCBtYWNoaW5lIGlzIHRoYXQgbWFjaGluZSdzIHRvIHN0YXJ0Lg0KaWYgW1sgJHVzZV9sb2NhbCA9PSAidHJ1ZSIgJiYgJGxvY2FsX21vZGVsICE9ICovKiBdXTsgdGhlbg0KICBsb2NhbF9zdGF0ZT0kKG9tYXJjaHktbW9kZWxzIHN0YXR1cyAtLWpzb24gMj4vZGV2L251bGwgfCBqcSAtciAtLWFyZyByZWNpcGUgIiRsb2NhbF9tb2RlbCIgJw0KICAgIChpZiAkcmVjaXBlID09ICIiIHRoZW4gLmxhc3QgLy8gIiIgZWxzZSAkcmVjaXBlIGVuZCkgYXMgJHJlY2lwZQ0KICAgIHwgLm1vZGVsc1skcmVjaXBlXSAvLyBlbXB0eSB8ICJcKC51bml0KS9cKC5zdWJfc3RhdGUpIicgMj4vZGV2L251bGwpDQogIGlmIFtbIC1uICRsb2NhbF9zdGF0ZSAmJiAkbG9jYWxfc3RhdGUgIT0gImFjdGl2ZS9ydW5uaW5nIiBdXTsgdGhlbg0KICAgIGlmIFtbICRpbmxpbmUgPT0gInRydWUiIF1dOyB0aGVuDQogICAgICBvbWFyY2h5LW1vZGVscy13YXJtdXAgJHtsb2NhbF9tb2RlbDorIiRsb2NhbF9tb2RlbCJ9IHx8IGV4aXQgMQ0KICAgIGVsc2UNCiAgICAgIGV4ZWMgb21hcmNoeS1sYXVuY2gtdHVpIC0tYXBwLWlkPSIkYXBwX2lkIiBvbWFyY2h5LWFnZW50IC0taW5saW5lICIke2xhdW5jaF9hcmdzW0BdfSINCiAgICBmaQ0KICBmaQ0KZmkNCg0KIyBBIGxvY2FsIG1vZGVsIHBvaW50cyBwaSBhdCB0aGUgbW9kZWwgYG9tYXJjaHkgbW9kZWxzIHVzZWAgcnVucywgdGhyb3VnaCBhDQojIGxhdW5jaC10aW1lIG92ZXJsYXkgT21hcmNoeSBvd25zLCBuZXZlciBieSBlZGl0aW5nIHBpJ3Mgb3duIGNvbmZpZy4NCmlmIFtbICR1c2VfbG9jYWwgPT0gInRydWUiIF1dOyB0aGVuDQogIG1hcGZpbGUgLXQgb3ZlcmxheSA8IDwob21hcmNoeS1tb2RlbHMgb3ZlcmxheSBwaSAke2xvY2FsX21vZGVsOisiJGxvY2FsX21vZGVsIn0pDQogIGlmICgoICR7I292ZXJsYXlbQF19ICE9IDMgKSk7IHRoZW4NCiAgICBvbWFyY2h5LW5vdGlmaWNhdGlvbi1zZW5kIC11IGNyaXRpY2FsICIkKG9tYXJjaHktaTE4biBhZ2VudHMubG9jYWxNaXNzaW5nKSIgIiQob21hcmNoeS1pMThuIGFnZW50cy5sb2NhbE1pc3NpbmdCb2R5KSINCiAgICBleGl0IDENCiAgZmkNCiAgY29tbWFuZCs9KC0tZXh0ZW5zaW9uICIke292ZXJsYXlbMF19IiAtLXByb3ZpZGVyICIke292ZXJsYXlbMV19IiAtLW1vZGVsICIke292ZXJsYXlbMl19IikNCmZpDQoNCiMgLS1wcm92aWRlciBzdGFydHMgdGhlIHNlc3Npb24gb24gb25lIG9mIHRoZSBwcm92aWRlcidzIG1vZGVscywgcGFzc2VkIGF0DQojIGxhdW5jaCByYXRoZXIgdGhhbiB3cml0dGVuIHRvIHRoZSBhZ2VudCdzIGNvbmZpZywgc28gaXQgbmV2ZXIgb3BlbnMgb24NCiMgYW5vdGhlciBwcm92aWRlcjogdGhlIG1vZGVsIHRoZSBhZ2VudCBsYXN0IHVzZWQgdGhlcmUsIHNvIGEgc3dpdGNoIG1hZGUgaW4NCiMgYSBzZXNzaW9uIHN0aWNrczsgZWxzZSB0aGUgb25lIHRoZSBwcm92aWRlcidzIHVzYWdlIHJlY29yZCBoYXMgc3BlbnQgbW9zdA0KIyB0b2tlbnMgb247IGVsc2UgdGhlIGZpcnN0IHRoZSBhZ2VudCBsaXN0cy4gVGhlIHJlY29yZCBuYW1lcyBhIG1vZGVsIGJ5IGl0cw0KIyBzaG9ydCBuYW1lICgiZGVlcHNlZWstdjQuMS1mbGFzaCIpLCBzbyB0aGUgYWdlbnQncyBvd24gbGlzdCBzdXBwbGllcyB0aGUgaWQNCiMgaXQga25vd3MgaXQgYnkgKCJhY2NvdW50cy9maXJld29ya3MvbW9kZWxzL2RlZXBzZWVrLXY0cDEtZmxhc2giKS4gQW4gYWdlbnQNCiMgdGhhdCBsaXN0cyBubyBtb2RlbHMgZm9yIHRoZSBwcm92aWRlciBvcGVucyBhcyBpdCB3YXMuDQppZiBbWyAtbiAkcHJvdmlkZXIgXV07IHRoZW4NCiAgcHJvdmlkZXJfaWQ9JHByb3ZpZGVyDQogIFtbICRwcm92aWRlciA9PSAiZmlyZXdvcmtzIiBdXSAmJiBwcm92aWRlcl9pZD0iZmlyZXdvcmtzLWFpIg0KICBwcm92aWRlcl9tb2RlbHM9JChvcGVuY29kZSBtb2RlbHMgMj4vZGV2L251bGwgfCBzZWQgLW4gInN8XiRwcm92aWRlcl9pZC98fHAiKQ0KICAjIE9wZW5Db2RlIGtlZXBzIHRoZSBtb2RlbHMgaXQgdXNlZCwgbGF0ZXN0IGZpcnN0Lg0KICBwcm92aWRlcl9sYXN0PSQoanEgLXIgLS1hcmcgcHJvdmlkZXIgIiRwcm92aWRlcl9pZCIgJ2ZpcnN0KC5yZWNlbnRbXT8gfCBzZWxlY3QoLnByb3ZpZGVySUQgPT0gJHByb3ZpZGVyKSB8IC5tb2RlbElEKSAvLyBlbXB0eScgXA0KICAgICIke1hER19TVEFURV9IT01FOi0kSE9NRS8ubG9jYWwvc3RhdGV9L29wZW5jb2RlL21vZGVsLmpzb24iIDI+L2Rldi9udWxsKQ0KDQogIHByb3ZpZGVyX3JlY29yZD0iJHtYREdfU1RBVEVfSE9NRTotJEhPTUUvLmxvY2FsL3N0YXRlfS9vbWFyY2h5L2FnZW50cy91c2FnZS8kcHJvdmlkZXIuanNvbiINCiAgcHJvdmlkZXJfbW9kZWw9JChhd2sgLXYgbGFzdD0iJHByb3ZpZGVyX2xhc3QiICcNCiAgICBGSUxFTkFNRSA9PSBBUkdWWzFdIHsgdXNlZFsrK2NvdW50XSA9ICQwOyBuZXh0IH0NCiAgICAkMCA9PSAiIiB7IG5leHQgfQ0KICAgIHsNCiAgICAgIGlmIChmaXJzdCA9PSAiIikgZmlyc3QgPSAkMA0KICAgICAgbGlzdGVkWyQwXSA9IDENCiAgICAgIHNob3J0ID0gJDANCiAgICAgIHN1YigvLipcLy8sICIiLCBzaG9ydCkNCiAgICAgIHdoaWxlIChtYXRjaChzaG9ydCwgL1swLTldcFswLTldLykpIHNob3J0ID0gc3Vic3RyKHNob3J0LCAxLCBSU1RBUlQpICIuIiBzdWJzdHIoc2hvcnQsIFJTVEFSVCArIDIpDQogICAgICBpZiAoIShzaG9ydCBpbiBpZCkpIGlkW3Nob3J0XSA9ICQwDQogICAgfQ0KICAgIEVORCB7DQogICAgICBpZiAobGFzdCBpbiBsaXN0ZWQpIHsgcHJpbnQgbGFzdDsgZXhpdCB9DQogICAgICBmb3IgKGkgPSAxOyBpIDw9IGNvdW50OyBpKyspIGlmICh1c2VkW2ldIGluIGlkKSB7IHByaW50IGlkW3VzZWRbaV1dOyBleGl0IH0NCiAgICAgIHByaW50IGZpcnN0DQogICAgfQ0KICAnIDwoanEgLXIgJy5tb2RlbFVzYWdlIC8vIHt9IHwgdG9fZW50cmllcyB8IHNvcnRfYnkoLShbLnZhbHVlW10/IHwgbnVtYmVyc10gfCBhZGQgLy8gMCkpIHwgLltdLmtleScgIiRwcm92aWRlcl9yZWNvcmQiIDI+L2Rldi9udWxsKSBcDQogICAgPChwcmludGYgJyVzXG4nICIkcHJvdmlkZXJfbW9kZWxzIikpDQoNCiAgaWYgW1sgLW4gJHByb3ZpZGVyX21vZGVsIF1dOyB0aGVuDQogICAgIyBUaGUgc2hhcmVkIGJhY2tncm91bmQgc2VydmljZSBuZXZlciBzZWVzIHRoZSBjaG9pY2UsIHNvIHJ1biBhIHByaXZhdGUgb25lLg0KICAgIG1vZGVsPSQoanEgLW5jIC0tYXJnIG1vZGVsICIkcHJvdmlkZXJfaWQvJHByb3ZpZGVyX21vZGVsIiAne21vZGVsOiAkbW9kZWx9JykNCiAgICBjb21tYW5kPShlbnYgIk9QRU5DT0RFX0NPTkZJR19DT05URU5UPSRtb2RlbCIgIiR7Y29tbWFuZFtAXX0iIC0tc3RhbmRhbG9uZSkNCiAgZmkNCmZpDQoNCiMgQW4gYWdlbnQgd2l0aCBubyB3YXkgdG8gdGFrZSBhIHN0YXJ0aW5nIHByb21wdCBzdGlsbCBvcGVucywgd2l0aCB0aGUgcHJvbXB0DQojIG9uIHRoZSBjbGlwYm9hcmQgdG8gcGFzdGUgYXMgaXRzIGZpcnN0IG1lc3NhZ2UsIHNvIGEgcHJvbXB0ZWQgbGF1bmNoIGZyb20gdGhlDQojIGFnZW50cyBwYW5lbCBvciBhIGNyYXNoIHJlcG9ydCBpcyBub3QgbG9zdC4NCmlmIFtbIC1uICR7cHJvbXB0Oi19ICYmIC1uICR7cHJvbXB0X3ZpYV9jbGlwYm9hcmQ6LX0gXV07IHRoZW4NCiAgcHJpbnRmICclcycgIiRwcm9tcHQiIHwgd2wtY29weQ0KICBvbWFyY2h5LW5vdGlmaWNhdGlvbi1zZW5kIC1nIPOwhYcgIiQob21hcmNoeS1pMThuIGFnZW50cy5wcm9tcHRPbkNsaXBib2FyZCAiJHByb21wdF92aWFfY2xpcGJvYXJkIikiIFwNCiAgICAiJChvbWFyY2h5LWkxOG4gYWdlbnRzLnByb21wdE9uQ2xpcGJvYXJkQm9keSkiDQpmaQ0KDQojIEEgbmV3IHNlc3Npb24gdXNlcyB0aGUgY3VycmVudCBzZWxlY3Rpb24gcmF0aGVyIHRoYW4gaXRzIHBhcmVudCdzIGFjY291bnQNCiMgcGluLiBFeHBsaWNpdCBwcm92aWRlciBob21lcyBzdGlsbCBvdmVycmlkZSB0aGUgc2VsZWN0aW9uLiBDYXJyeSB0aGUgbmV3IHBpbg0KIyBpbiB0aGUgY29tbWFuZCwgc2luY2UgdGVybWluYWxzIGxhdW5jaGVkIHRocm91Z2ggdXdzbSBkb24ndCBpbmhlcml0IG91ciBlbnYuDQpjYXNlICIkYWdlbnQiIGluDQpjbGF1ZGUpIGhvbWVfZW52PSJDTEFVREVfQ09ORklHX0RJUiIgOzsNCmNvZGV4KSBob21lX2Vudj0iQ09ERVhfSE9NRSIgOzsNCmdyb2spIGhvbWVfZW52PSJHUk9LX0hPTUUiIDs7DQoqKSBob21lX2Vudj0iIiA7Ow0KZXNhYw0KaWYgW1sgLW4gJGhvbWVfZW52IF1dOyB0aGVuDQogIGFjY291bnRfcGluPSJPTUFSQ0hZX0FHRU5UXyR7YWdlbnReXn1fSE9NRSINCiAgaWYgW1sgJGFjY291bnRfaG9tZV9vdmVycmlkZGVuID09ICJ0cnVlIiBdXTsgdGhlbg0KICAgIGFjY291bnRfZW52PShlbnYgLXUgIiRob21lX2VudiIgIiRhY2NvdW50X3Bpbj0kYWNjb3VudF9ob21lX292ZXJyaWRlIikNCiAgICBbWyAtbiAkYWNjb3VudF9ob21lX292ZXJyaWRlIF1dICYmIGFjY291bnRfZW52Kz0oIiRob21lX2Vudj0kYWNjb3VudF9ob21lX292ZXJyaWRlIikNCiAgICBjb21tYW5kPSgiJHthY2NvdW50X2VudltAXX0iICIke2NvbW1hbmRbQF19IikNCiAgZWxzZQ0KICAgIGlmIFtbIC12ICRhY2NvdW50X3BpbiAmJiAkeyFob21lX2VudjotfSA9PSAiJHshYWNjb3VudF9waW59IiBdXTsgdGhlbg0KICAgICAgdW5zZXQgIiRob21lX2VudiINCiAgICBmaQ0KICAgIHVuc2V0ICIkYWNjb3VudF9waW4iDQogICAgaWYgW1sgLXogJHshaG9tZV9lbnY6LX0gXV07IHRoZW4NCiAgICAgIGhvbWU9JChvbWFyY2h5LWFnZW50LWFjY291bnQtaG9tZSAiJGFnZW50IikNCiAgICAgIGFjY291bnRfZW52PShlbnYgLXUgIiRob21lX2VudiIgIiRhY2NvdW50X3Bpbj0kaG9tZSIpDQogICAgICBbWyAtbiAkaG9tZSBdXSAmJiBhY2NvdW50X2Vudis9KCIkaG9tZV9lbnY9JGhvbWUiKQ0KICAgICAgY29tbWFuZD0oIiR7YWNjb3VudF9lbnZbQF19IiAiJHtjb21tYW5kW0BdfSIpDQogICAgZWxpZiBbWyAkaW5saW5lICE9ICJ0cnVlIiBdXTsgdGhlbg0KICAgICAgY29tbWFuZD0oZW52ICIkaG9tZV9lbnY9JHshaG9tZV9lbnZ9IiAiJHtjb21tYW5kW0BdfSIpDQogICAgZmkNCiAgZmkNCmZpDQoNCiMgQWdlbnRzIHRoYXQgbmV2ZXIgc2V0IGEgd2luZG93IHRpdGxlIG9mIHRoZWlyIG93biBnZXQgYSBwcm9wZXIgbmFtZSBpbnN0ZWFkDQojIG9mIHRoZWlyIGJpbmFyeSdzICgiYWd5IikuDQpjYXNlICIkYWdlbnQiIGluDQphZ3kpIHRpdGxlPSLil4YgQW50aWdyYXZpdHkiIDs7DQoqKSB0aXRsZT0iIiA7Ow0KZXNhYw0KDQppZiBbWyAkaW5saW5lID09ICJ0cnVlIiBdXTsgdGhlbg0KICBbWyAtbiAkdGl0bGUgXV0gJiYgcHJpbnRmICdcZV0yOyVzXGEnICIkdGl0bGUiDQogIGV4ZWMgIiR7Y29tbWFuZFtAXX0iDQplbHNlDQogICMgQSBmaXhlZCBhcHAtaWQgcmF0aGVyIHRoYW4gdGhlIGRlZmF1bHQgb3JnLm9tYXJjaHkuPGJpbmFyeT4sIHNvIGV2ZXJ5IGFnZW50DQogICMgd2luZG93IHNoYXJlcyBvbmUgY2xhc3MgZm9yIHdpbmRvdyBydWxlcyBhbmQgdGhlbWVzIHRvIHNpbmdsZSBvdXQuDQogIGV4ZWMgb21hcmNoeS1sYXVuY2gtdHVpIC0tYXBwLWlkPSIkYXBwX2lkIiAke3RpdGxlOisiLS10aXRsZT0kdGl0bGUifSAiJHtjb21tYW5kW0BdfSINCmZpDQo="
state_root = Path.home()/".local/state/omarchy/experiments/agent-closure-2026-12-08"
runtime_root = state_root/"codex-standalone-download-05"/"runtime"
codex = runtime_root/"bin/codex"
if not codex.is_file():
    raise RuntimeError("validated isolated Codex runtime is missing")

base = state_root/CASE
base.mkdir(parents=True, exist_ok=False)
home = base/"home"
codex_home = base/"codex-home"
work = base/"work"
bindir = base/"bin"
source_root = base/"source"
for path in (home, codex_home, work, bindir, source_root):
    path.mkdir(parents=True)
source = source_root/"omarchy-agent"
source_bytes = base64.b64decode(SOURCE_B64)
if hashlib.sha256(source_bytes).hexdigest().upper() != EXPECTED_SOURCE_SHA256:
    raise RuntimeError("embedded fixed Omarchy source hash mismatch")
source.write_bytes(source_bytes.replace(b"\r\n", b"\n"))
source.chmod(0o755)

isolated_codex = codex

work.mkdir(exist_ok=True)
first_marker = "CODEX_SESSION_MEMORY_2026_12_08_R11"
continue_marker = "CODEX_CONTINUE_MEMORY_2026_12_08_R11"

existing_key = Path.home()/".local/state/omarchy/experiments/omarchy-agent-integration-2026-12-07-01/api-key"
if not existing_key.is_file():
    raise RuntimeError("isolated model key fixture is absent")
api_key = existing_key.read_text(encoding="utf-8").strip()

overlay_root = home/".config/omarchy/agent-local/overlays"
overlay_root.mkdir(parents=True)
overlay = {
    "baseUrl": f"http://127.0.0.1:{PORT}/v1",
    "model": RID,
    "name": "Qwen2.5 0.5B Instruct Q4_K_M",
    "keyFile": str(home/".config/omarchy/agent-local/key"),
    "contextWindow": 4096,
    "maxTokens": 256,
}
(overlay_root/"qwen.json").write_text(json.dumps(overlay, indent=2), encoding="utf-8")
key_target = home/".config/omarchy/agent-local/key"
key_target.parent.mkdir(parents=True, exist_ok=True)
key_target.write_text(api_key, encoding="utf-8")

requests = []
class Proxy(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *args):
        pass
    def _handle(self):
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = self.rfile.read(length) if length else b""
        meta = {"method": self.command, "path": self.path, "request_bytes": len(body)}
        try:
            payload = json.loads(body or b"{}")
            original_input = payload.get("input") or []
            item_summary = [{"type": item.get("type"), "role": item.get("role"), "serialized_chars": len(json.dumps(item, ensure_ascii=False))} for item in original_input if isinstance(item, dict)]
            conversation_input = [item for item in original_input if isinstance(item, dict) and item.get("role") in ("user", "assistant")]
            meta.update({"model": payload.get("model"), "stream": payload.get("stream"), "input_items": len(original_input) if isinstance(original_input, list) else None, "input_item_summary": item_summary, "original_instruction_chars": len(payload.get("instructions") or ""), "original_tool_count": len(payload.get("tools") or [])})
            payload["instructions"] = "Use the conversation history. Reply with only the exact requested canary and no other text."
            payload["input"] = conversation_input
            payload["tools"] = []
            payload.pop("tool_choice", None)
            payload.pop("parallel_tool_calls", None)
            payload["max_output_tokens"] = 64
            body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            meta.update({"adapted_instruction_chars": len(payload["instructions"]), "adapted_tool_count": 0, "adapted_input_items": len(conversation_input), "adapted_request_bytes": len(body), "adaptation": "removed built-in tool schemas and non-conversation developer/system items; preserved user and assistant conversation items"})
        except Exception:
            payload = None
        headers = {k:v for k,v in self.headers.items() if k.lower() not in ("host", "content-length", "connection", "transfer-encoding")}
        headers["Authorization"] = "Bearer " + api_key
        headers["Host"] = "127.0.0.1:56472"
        conn = http.client.HTTPConnection("192.0.2.36", 56472, timeout=300)
        try:
            headers["Content-Length"] = str(len(body))
            conn.request(self.command, self.path, body=body, headers=headers)
            response = conn.getresponse()
            data = response.read()
            meta.update({"status": response.status, "response_bytes": len(data)})
            self.send_response(response.status, response.reason)
            for k,v in response.getheaders():
                if k.lower() not in ("content-length", "connection", "transfer-encoding"):
                    self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            self.wfile.flush()
        finally:
            conn.close()
            requests.append(meta)
    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = do_HEAD = _handle

proxy = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Proxy)
proxy.daemon_threads = True
threading.Thread(target=proxy.serve_forever, daemon=True).start()

codex_config = codex_home/"config.toml"
codex_config.write_text(
    f'''model = "{RID}"
model_provider = "omarchy_local"
approval_policy = "never"
sandbox_mode = "read-only"

[model_providers.omarchy_local]
name = "Omarchy local test provider"
base_url = "http://127.0.0.1:{PORT}/v1"
wire_api = "responses"
env_key = "OMARCHY_TEST_API_KEY"
requires_openai_auth = false
supports_websockets = false

[features]
shell_tool = false
''', encoding="utf-8")

wrapper_records = []
wrapper = bindir/"codex"
wrapper.write_text(f'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
argv=sys.argv[1:]
record={{"argv":argv,"cwd":os.getcwd(),"CODEX_HOME":os.environ.get("CODEX_HOME"),"OMARCHY_AGENT_CODEX_HOME":os.environ.get("OMARCHY_AGENT_CODEX_HOME")}}
Path({str(base/"launcher-calls.jsonl")!r}).open("a").write(json.dumps(record)+"\\n")
if not argv or argv[0] != "--approve-for-me":
    raise SystemExit("Unexpected Omarchy Codex launch arguments")
argv=argv[1:]
if argv[:1] == ["resume"]:
    if len(argv) > 1 and argv[1] == "--last":
        command=[{str(isolated_codex)!r},"exec","resume","--last","--json","--skip-git-repo-check"]
        prompt=argv[3:]
    else:
        command=[{str(isolated_codex)!r},"exec","resume",*argv[1:2],"--json","--skip-git-repo-check"]
        prompt=argv[2:]
else:
    command=[{str(isolated_codex)!r},"exec","--json","--approve-for-me","--skip-git-repo-check"]
    prompt=argv
if prompt[:1] == ["--"]:
    prompt=prompt[1:]
command += prompt
raise SystemExit(__import__("subprocess").run(command).returncode)
''', encoding="utf-8")
wrapper.chmod(0o755)

def helper(name, body):
    path = bindir/name
    path.write_text("#!/bin/bash\n"+body+"\n", encoding="utf-8")
    path.chmod(0o755)
helper("omarchy-cmd-missing", "exit 1")
helper("omarchy-agent-account-home", f"printf '%s\\n' {str(codex_home)!r}")
env = {
    **os.environ,
    "HOME": str(home),
    "CODEX_HOME": str(codex_home),
    "OMARCHY_AGENT_CODEX_HOME": str(codex_home),
    "OMARCHY_TEST_API_KEY": api_key,
    "XDG_CONFIG_HOME": str(home/".config"),
    "XDG_DATA_HOME": str(home/".local/share"),
    "XDG_STATE_HOME": str(home/".local/state"),
    "XDG_CACHE_HOME": str(home/".cache"),
    "PATH": str(bindir)+os.pathsep+os.environ.get("PATH", ""),
    "NO_PROXY": "127.0.0.1,localhost,192.0.2.36",
    "no_proxy": "127.0.0.1,localhost,192.0.2.36",
}

def run(label, args):
    started = time.monotonic()
    proc = subprocess.run(args, env=env, cwd=work, text=True, capture_output=True, timeout=240)
    return {"label": label, "argv": args, "returncode": proc.returncode, "elapsed_seconds": round(time.monotonic()-started, 3), "stdout": proc.stdout, "stderr": proc.stderr}

launcher_calls = [str(source), "--inline", "--agent", "codex"]
first = run("new-session", launcher_calls+["--prompt", f"Remember this session canary: {first_marker}. Reply with exactly the canary and no other text."])
calls_after_first = [json.loads(x) for x in (base/"launcher-calls.jsonl").read_text().splitlines()]
session_ids = set(re.findall(r"(?i)\b[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\b", first["stdout"]))
for session_file in (codex_home/"sessions").rglob("*.jsonl") if (codex_home/"sessions").is_dir() else []:
    try:
        for line in session_file.read_text(errors="replace").splitlines():
            item=json.loads(line)
            if item.get("type")=="session_meta" and item.get("payload",{}).get("id"):
                session_ids.add(item["payload"]["id"])
    except Exception:
        pass
if len(session_ids) != 1:
    raise RuntimeError(f"expected one created Codex session, found {len(session_ids)}")
session_id = next(iter(session_ids))
specified = run("specified-session", launcher_calls+["--session", session_id, "--prompt", "What was the first line I asked you to remember? Reply with only that line."])
continued = run("continue-last", launcher_calls+["--continue", "--prompt", f"Remember the newest session canary: {continue_marker}. Reply with exactly the canary and no other text."])
resumed_continue = run("continue-last-followup", launcher_calls+["--continue", "--prompt", "What was the second line I asked you to remember? Reply with only that line."])
proxy.shutdown()
proxy.server_close()
calls = [json.loads(x) for x in (base/"launcher-calls.jsonl").read_text().splitlines()]
jsonl_files = sorted(str(p.relative_to(codex_home)) for p in codex_home.rglob("*.jsonl"))
checks = {
    "fixed_omarchy_source_hash_matches": hashlib.sha256(source_bytes).hexdigest().upper()==EXPECTED_SOURCE_SHA256,
    "execution_copy_is_only_lf_normalized": hashlib.sha256(source.read_bytes()).hexdigest().upper()==EXPECTED_EXECUTION_SOURCE_SHA256,
    "codex_version_0174": "codex-cli 0.174.0" in subprocess.run([str(isolated_codex),"--version"],text=True,capture_output=True,timeout=30).stdout,
    "new_session_returncode_zero": first["returncode"]==0,
    "new_session_answer_matches_fixture": first_marker in first["stdout"],
    "new_session_id_created": bool(session_id),
    "specified_session_returncode_zero": specified["returncode"]==0,
    "specified_session_answer_restores_context": first_marker in specified["stdout"],
    "specified_session_route_used": len(calls)>=2 and calls[1]["argv"][0:3]==["--approve-for-me","resume",session_id],
    "continue_returncode_zero": continued["returncode"]==0,
    "continue_latest_answer_matches_fixture": continue_marker in continued["stdout"],
    "continue_followup_restores_context": resumed_continue["returncode"]==0 and continue_marker in resumed_continue["stdout"],
    "continue_route_used": len(calls)>=4 and calls[2]["argv"][0:3]==["--approve-for-me","resume","--last"] and calls[3]["argv"][0:3]==["--approve-for-me","resume","--last"],
    "all_responses_requests_succeeded": len(requests)>=4 and all(x.get("status")==200 for x in requests),
    "all_model_requests_use_expected_model": all(x.get("model")==RID for x in requests),
    "compatibility_adapter_preserved_conversation_items": all(x.get("adapted_input_items",0)>0 and x.get("adapted_tool_count")==0 for x in requests),
    "session_records_persisted_in_isolated_codex_home": bool(jsonl_files),
    "isolated_home_used_for_all_calls": all(Path(x.get("CODEX_HOME","")).resolve()==codex_home.resolve() for x in calls),
}
checks["all_checks_pass"] = all(checks.values())
record = {
    "case": CASE,
    "classification": "fixed-omarchy-launcher-real-codex-responses-provider-and-session-closure",
    "source": {"path": str(source), "original_sha256": hashlib.sha256(source_bytes).hexdigest().upper(), "execution_copy_sha256": hashlib.sha256(source.read_bytes()).hexdigest().upper(), "execution_copy_change": "CRLF converted to LF so the Linux shebang is executable"},
    "codex": {"path": str(isolated_codex), "version": "0.174.0", "config_path": str(codex_config)},
    "canaries": {"specified_session": first_marker, "continue_last": continue_marker},
    "session_id": session_id,
    "runs": [first, specified, continued, resumed_continue],
    "launcher_calls": calls,
    "model_requests": requests,
    "compatibility_adapter": "The experiment proxy removes Codex built-in tool schemas and non-conversation developer/system items, then uses a short instruction so the existing 4096-token local model can receive Codex user and assistant session history.",
    "persisted_jsonl_files": jsonl_files,
    "checks": checks,
}
serialized = json.dumps(record, ensure_ascii=False, indent=2)
(base/"result.json").write_text(serialized, encoding="utf-8")
upload_file(CASE, "result.json", serialized)
upload_file(CASE, "codex-config.toml", codex_config.read_text())
upload_file(CASE, "launcher-calls.jsonl", (base/"launcher-calls.jsonl").read_text())
print(serialized)
if not checks["all_checks_pass"]:
    raise RuntimeError("Codex Omarchy closure failed")
