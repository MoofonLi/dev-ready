import { createFileRoute } from "@tanstack/react-router"

import { Footer } from "@/components/Common/Footer"

export const Route = createFileRoute("/book")({
  component: Book,
  head: () => ({ meta: [{ title: "Book a table - Morning Kettle" }] }),
})

function Book() {
  return (
    <div className="flex min-h-svh flex-col">
      <main className="mx-auto w-full max-w-md flex-1 p-6">
        <h1 className="mb-6 text-2xl font-bold">Book a table</h1>
        <p>Online booking opens soon.</p>
      </main>
      <Footer />
    </div>
  )
}
