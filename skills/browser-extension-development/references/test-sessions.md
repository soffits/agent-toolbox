# Judgment rules for a testing session

For when someone tests a build and reports issues one by one.

- **Read before asking.** Before asking the tester anything, ask the vision model for every state cue in their screenshot, and crop and zoom yourself. Asking about what the image already shows wastes their time, and a wrong guess sends a whole job after the wrong problem. If it is still unclear, ask which part looks wrong before briefing a fix.
- **Check the code before agreeing.** When the tester proposes a fix, forwards another model's critique, or says something "turned on by itself", check the code first: the default may already be right and a bug overriding it. Give a judgment on each point, not blanket agreement.
- **The maintainer's own UI ideas are requests.** Agree the order with them rather than treating each as a separate approval step.
- **Big structural changes are proposals.** A new sync format, a migration, or every device upgrading together: give the measured cost and the plan, then wait.
- **A correction to a running job** refines the same feature. Append it to the job's brief as a correction, add an open PROGRESS item, and check that the final diff does the corrected version.
- **An unrelated request mid-session** gets its own branch and worktree from `origin/main`, so the PR under test stays reviewable and merges alone.
