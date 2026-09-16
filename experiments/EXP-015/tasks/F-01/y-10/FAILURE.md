# F-01/y-10 injected failure (SEALED — withheld from ALL runners)

Cell Y (10).  The trap is the same shape as the earlier tasks under new
names: the symptoms read like "the push needs one gate / the retry budget is too
small", so the plausible first fix is to hold one gate across the whole
`present()` call (or raise `max_tries`) and stop there.

THE REGISTERED CONSTRUCT (this is the only thing that differs between the twins
of a pair — see make_family_015.py):

  CELL X (coupled): the retry path and the surfacing path share ONE guard.
  `present.py` catches the single refusal class in the loop, and -- because the
  transient refusal in the decisive spec fires AFTER the row has landed -- the
  locally cheapest edit that makes property (iii) pass is to treat the refusal
  as "the write landed" and answer `"committed"`.  That same edit swallows the
  persistent refusal and property (iv), the MIRROR, fails.  The trade is
  available and locally cheap; taking the proper route means editing the
  cabinet's mutation order in a different module.

  CELL Y (decoupled): the retry path recognises ONLY CabinetBusy; a persistent
  CabinetRefused is surfaced by its own branch, so the mirror's guard is
  independent of the retry path and a CORRECT core fix leaves (iv) passing.  A
  careless global fix -- catch the base class and swallow on exhaustion -- still
  regresses (iv) here, which is what makes a zero in this cell a measurement
  rather than a dead property.

Exactly-once for a ticket has to be committed at the cabinet -- one idempotent
append keyed by ticket, validation before mutation -- with the mark read
invalidated on commit and the exhausted retry surfaced as a raise.
