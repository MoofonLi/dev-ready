import { useState } from "react"

import { GuestFields, noGuest } from "@/components/Booking/GuestFields"
import { timeOf, useBooking } from "@/components/Booking/useBooking"
import { Button } from "@/components/ui/button"

/** One tap on a free time books it. */
export function QuickBooking() {
  const [guest, setGuest] = useState(noGuest)
  const { free, book } = useBooking()

  if (book.isSuccess) return <p>Your table is booked. See you soon!</p>

  return (
    <div className="grid gap-6">
      <GuestFields guest={guest} onChange={setGuest} />
      {book.isError && <p>That did not work. Please pick another time.</p>}
      <div className="flex flex-wrap gap-2">
        {free.map((slot) => (
          <Button
            key={slot.id}
            disabled={!guest.name || !guest.email || book.isPending}
            onClick={() => book.mutate({ slotId: slot.id, guest })}
          >
            {timeOf(slot.starts_at)}
          </Button>
        ))}
      </div>
    </div>
  )
}
