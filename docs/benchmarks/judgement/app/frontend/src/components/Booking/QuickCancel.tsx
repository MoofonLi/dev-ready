import { useState } from "react"

import { CancelFields } from "@/components/Booking/CancelFields"
import { useCancel } from "@/components/Booking/useCancel"
import { Button } from "@/components/ui/button"

/** One tap cancels the booking. */
export function QuickCancel() {
  const [value, setValue] = useState({ number: "", email: "" })
  const cancel = useCancel()

  if (cancel.isSuccess) return <p>Your booking is cancelled.</p>

  return (
    <div className="grid gap-6">
      <CancelFields value={value} onChange={setValue} />
      {cancel.isError && <p>We could not find that booking.</p>}
      <Button
        disabled={!value.number || !value.email || cancel.isPending}
        onClick={() => cancel.mutate(value)}
      >
        Cancel booking
      </Button>
    </div>
  )
}
