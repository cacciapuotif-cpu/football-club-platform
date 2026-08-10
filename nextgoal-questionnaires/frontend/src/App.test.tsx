import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { App } from "./App";

const definition = {
  questionnaire_id: "00000000-0000-0000-0000-000000000001",
  code: "daily",
  name: "Check quotidiano",
  type: "daily_wellness",
  version: "v1",
  questions: [
    { code: "energy", text: "Energia", scale: "likert5", min: 1, max: 5 },
    { code: "rpe", text: "Fatica", scale: "cr10", min: 0, max: 10 },
    { code: "hours", text: "Ore", scale: "numeric", min: 0, max: 24 },
    { code: "mood", text: "Umore", scale: "choice", min: null, max: null },
  ],
};

function response(status: number, body: unknown = {}): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

async function renderLoaded(postStatus = 201) {
  const fetchMock = vi.fn()
    .mockResolvedValueOnce(response(200, definition))
    .mockResolvedValueOnce(response(postStatus));
  vi.stubGlobal("fetch", fetchMock);
  const user = userEvent.setup();
  render(<App token="secret-token" />);
  await screen.findByRole("heading", { name: "Check quotidiano" });
  return { user, fetchMock };
}

async function completeForm(user: ReturnType<typeof userEvent.setup>) {
  const energyGroup = screen.getByRole("group", { name: "Energia" });
  await user.click(within(energyGroup).getByRole("radio", { name: "4" }));
  const rpeGroup = screen.getByRole("group", { name: "Fatica" });
  await user.click(rpeGroup.querySelector<HTMLInputElement>('input[value="6"]')!);
  await user.type(screen.getByLabelText("Ore"), "8");
  await user.type(screen.getByLabelText("Umore"), "sereno");
  await user.click(screen.getByRole("button", { name: "Invia risposte" }));
}

describe("questionnaire form", () => {
  it("renders all scale controls from the GET without PII", async () => {
    await renderLoaded();

    expect(screen.getByRole("group", { name: "Energia" })).toBeInTheDocument();
    expect(screen.getByRole("group", { name: "Fatica" })).toBeInTheDocument();
    expect(screen.getByLabelText("Ore")).toHaveAttribute("type", "number");
    expect(screen.getByLabelText("Umore")).toHaveAttribute("type", "text");
    expect(document.body).not.toHaveTextContent("athlete_id");
  });

  it("shows one generic message when the token is invalid", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response(400, { detail: "anything" })));
    render(<App token="bad-token" />);

    expect(await screen.findByRole("heading", { name: "link non valido o scaduto" })).toBeInTheDocument();
  });

  it.each([
    [201, "Grazie"],
    [409, "già inviato"],
    [403, "consenso non disponibile"],
  ])("maps submit status %s to %s", async (status, heading) => {
    const { user } = await renderLoaded(status as number);
    await completeForm(user);
    expect(await screen.findByRole("heading", { name: heading })).toBeInTheDocument();
  });

  it("shows server 422 errors inline without logging the token", async () => {
    const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const { user } = await renderLoaded(422);
    await completeForm(user);

    await waitFor(() => expect(screen.getAllByText("Controlla questa risposta")).toHaveLength(4));
    expect(consoleSpy).not.toHaveBeenCalled();
  });
});
