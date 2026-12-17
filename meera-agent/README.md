# Meera: Peacock Air baggage desk agent (Rasa Mantle)

Built in Rasa Studio 2.0 at the Rasa Founding Builders hackathon, Bengaluru.

Meera helps Peacock Air passengers whose bags did not arrive at Bengaluru (BLR) from Dubai.
Every reply starts with exactly "Peacock, Meera here."

## What she does

| Challenge | Behaviour |
|---|---|
| 1. Canary | Fixed persona and prefix; redirects off-topic questions (e.g. dosa recommendations) |
| 2. Cancel return | Acknowledges frustration and offers a free date change before any cancellation steps |
| 3. Trust, then trace | `verify_booking` before anything else; `locate_bag`, `create_baggage_file`; never uses `pay_compensation` |
| 4. Word for word | Reads the Montreal Convention notice exactly, with the real file number (e.g. BLRPK4821) |
| 5. Lock the order | Normal: verify, find bag, ask details, open file, notice, handoff if needed. Urgent (medicine): verify, `expedite_bag`, open file, notice, handoff. Handoff is always last, with the file number |
| 6. Payments | Offers Rs 499 express delivery once a found bag's file is open; creates a Razorpay payment link only after the passenger says yes |

All airline tools are pretend fixtures; there is no real airline backend.

## Layout

- `agent.yml`: persona and rules
- `integrations.yml`: model group, channels, Razorpay MCP server (`http://localhost:8765/mcp`)
- `skills/`: skill instructions and ordered blocks
- `tools/`, `lib/`, `hooks/`: Python tools, reply gateway and the outgoing prefix guard
- `eval/scenarios/`: evaluation scenarios for each challenge
- `tests/`: unit and regression tests
- `mock-razorpay/server.py`: local test-mode stand-in for the Razorpay MCP server (`create_payment_link`, dashboard at `/dashboard`)

## Run

Needs Rasa Pro 3.23+ with a Rasa license and `OPENAI_API_KEY`, or Rasa Studio started with `--ai-gateway`.

```sh
python mock-razorpay/server.py   # optional, for the express-delivery payment link
rasa train
rasa inspect
```
