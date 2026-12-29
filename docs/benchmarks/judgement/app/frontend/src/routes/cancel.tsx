import { createFileRoute } from "@tanstack/react-router"

import { Footer } from "@/components/Common/Footer"

export const Route = createFileRoute("/cancel")({
  component: Cancel,
  head: () => ({ meta: [{ title: "Cancel a booking - Morning Kettle" }] }),
})

function Cancel() {
  return (
    <div className="flex min-h-svh flex-col">
      <main className="mx-auto w-full max-w-md flex-1 p-6">
        <h1 className="mb-6 text-2xl font-bold">Cancel a booking</h1>
        <p>Cancelling online is possible soon.</p>
      </main>
      <Footer />
    </div>
  )
}
