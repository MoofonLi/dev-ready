import { useState } from "react"

import { CancelFields } from "@/components/Booking/CancelFields"
import { useCancel } from "@/components/Booking/useCancel"
import { Button } from "@/components/ui/button"

/** A tap shows what will be cancelled, and a second one confirms it. */
export function ReviewedCancel() {
  const [value, setValue] = useState({ number: "", email: "" })
  const [asking, setAsking] = useState(false)
  const cancel = useCancel()

  if (cancel.isSuccess) return <p>Your booking is cancelled.</p>

  if (asking) {
    return (
      <div className="grid gap-4">
        <p>Cancel booking {value.number}?</p>
        {cancel.isError && <p>We could not find that booking.</p>}
        <Button
          variant="destructive"
          disabled={cancel.isPending}
          onClick={() => cancel.mutate(value)}
        >
          Yes, cancel it
        </Button>
        <Button variant="outline" onClick={() => setAsking(false)}>
          Keep it
        </Button>
      </div>
    )
  }

  return (
    <div className="grid gap-6">
      <CancelFields value={value} onChange={setValue} />
      <Button
        disabled={!value.number || !value.email}
        onClick={() => setAsking(true)}
      >
        Continue
      </Button>
    </div>
  )
}
