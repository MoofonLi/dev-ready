import { useState } from "react"

import { GuestFields, noGuest } from "@/components/Booking/GuestFields"
import { timeOf, useBooking } from "@/components/Booking/useBooking"
import { Button } from "@/components/ui/button"

/** A tap picks a time, and a second one confirms the summary. */
export function ReviewedBooking() {
  const [guest, setGuest] = useState(noGuest)
  const [slotId, setSlotId] = useState<number | null>(null)
  const { free, book } = useBooking()
  const chosen = free.find((slot) => slot.id === slotId)

  if (book.isSuccess) return <p>Your table is booked. See you soon!</p>

  if (chosen) {
    return (
      <div className="grid gap-4">
        <p>
          {guest.name}, {timeOf(chosen.starts_at)}
        </p>
        {book.isError && <p>That did not work. Please pick another time.</p>}
        <Button
          disabled={book.isPending}
          onClick={() => book.mutate({ slotId: chosen.id, guest })}
        >
          Confirm booking
        </Button>
        <Button variant="outline" onClick={() => setSlotId(null)}>
          Back
        </Button>
      </div>
    )
  }

  return (
    <div className="grid gap-6">
      <GuestFields guest={guest} onChange={setGuest} />
      <div className="flex flex-wrap gap-2">
        {free.map((slot) => (
          <Button
            key={slot.id}
            variant="outline"
            disabled={!guest.name || !guest.email}
            onClick={() => setSlotId(slot.id)}
          >
            {timeOf(slot.starts_at)}
          </Button>
        ))}
      </div>
    </div>
  )
}
