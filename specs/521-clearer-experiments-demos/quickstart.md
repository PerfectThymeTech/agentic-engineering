# Try it

In a temporary folder with a test project where both are off:

1. `cycle start ... --enable spike --enable demo` returns `switchedOn`; the project itself is unchanged.
2. Add a question with the variant `spike`, show its card and answer it. Add the experiment, approve its plan,
   run `gate spike`: allowed.
3. The same with `demo` up to the final media.
4. Save the cycle, once directly and once through an upload. The summary says what was switched on, and
   `project-manifest.json` has both on.
   Do steps 1 to 3 once with a request instead of the two cards: `question answer --from-request --text "<words>"`.
   The first card is then the approval of the plan, and `question budget` shows no card for whether. Save this
   cycle too: `questions.json` of the project has the same words.
5. Start the next cycle without `--enable`: both are still on.
6. In the open cycle, `cycle start --resume --enable demo` is refused with the reason.
