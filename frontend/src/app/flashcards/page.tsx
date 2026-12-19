"use client";

import { useCallback, useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { Alert } from "@/components/Alert";
import { EmptyState } from "@/components/EmptyState";
import { CardSkeletonGrid } from "@/components/Skeleton";
import { Dialog } from "@/components/Dialog";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { Field, inputClasses } from "@/components/Field";
import { useAuth } from "@/components/AuthContext";
import { formatDate } from "@/lib/format";
import type { Flashcard, FlashcardDeck } from "@/lib/types";
import {
  ArrowLeftIcon,
  ArrowRightIcon,
  CardsIcon,
  CheckCircleIcon,
  PlayIcon,
  PlusIcon,
  RotateIcon,
  TrashIcon,
} from "@/components/Icons";

export default function FlashcardsPage() {
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const [decks, setDecks] = useState<FlashcardDeck[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeDeck, setActiveDeck] = useState<FlashcardDeck | null>(null);
  const [cards, setCards] = useState<Flashcard[]>([]);
  const [dueCards, setDueCards] = useState<Flashcard[]>([]);
  const [cardsLoading, setCardsLoading] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [deckTitle, setDeckTitle] = useState("");
  const [deckDescription, setDeckDescription] = useState("");
  const [deckError, setDeckError] = useState("");
  const [creatingDeck, setCreatingDeck] = useState(false);
  const [addCardOpen, setAddCardOpen] = useState(false);
  const [front, setFront] = useState("");
  const [back, setBack] = useState("");
  const [cardError, setCardError] = useState("");
  const [addingCard, setAddingCard] = useState(false);
  const [cardToDelete, setCardToDelete] = useState<Flashcard | null>(null);
  const [deletingCard, setDeletingCard] = useState(false);
  const [reviewMode, setReviewMode] = useState(false);
  const [reviewCards, setReviewCards] = useState<Flashcard[]>([]);
  const [reviewIndex, setReviewIndex] = useState(0);
  const [showBack, setShowBack] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [reviewedCount, setReviewedCount] = useState(0);
  const [reviewError, setReviewError] = useState("");

  const loadDecks = useCallback(async () => {
    try {
      const res = await apiFetch("/api/study/flashcards/decks");
      if (!res.ok) throw new Error("We could not load your flashcard decks.");
      setDecks((await res.json()) as FlashcardDeck[]);
      setError("");
    } catch (loadError) {
      setError(
        loadError instanceof Error ? loadError.message : "We could not load your flashcard decks."
      );
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiFetch("/api/study/flashcards/decks");
        if (!res.ok) throw new Error("We could not load your flashcard decks.");
        const data = (await res.json()) as FlashcardDeck[];
        if (!cancelled) {
          setDecks(data);
          setError("");
        }
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "We could not load your flashcard decks."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, isAuthenticated]);

  function retryLoad() {
    setLoading(true);
    void loadDecks();
    if (activeDeck) void loadCards(activeDeck);
  }

  async function loadCards(deck: FlashcardDeck) {
    setCardsLoading(true);
    setError("");
    try {
      const [allRes, dueRes] = await Promise.all([
        apiFetch(`/api/study/flashcards?deck_id=${deck.id}`),
        apiFetch(`/api/study/flashcards?deck_id=${deck.id}&due_only=true`),
      ]);
      if (!allRes.ok) throw new Error("We could not load the cards in this deck.");
      setCards((await allRes.json()) as Flashcard[]);
      setDueCards(dueRes.ok ? ((await dueRes.json()) as Flashcard[]) : []);
    } catch (loadError) {
      setError(
        loadError instanceof Error ? loadError.message : "We could not load the cards in this deck."
      );
    } finally {
      setCardsLoading(false);
    }
  }

  async function selectDeck(deck: FlashcardDeck) {
    setActiveDeck(deck);
    setReviewMode(false);
    await loadCards(deck);
  }

  async function handleCreateDeck(event: React.FormEvent) {
    event.preventDefault();
    const title = deckTitle.trim();
    if (!title) {
      setDeckError("Enter a title for the deck.");
      return;
    }
    setCreatingDeck(true);
    setDeckError("");
    try {
      const res = await apiFetch("/api/study/flashcards/decks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, description: deckDescription.trim() || null }),
      });
      if (!res.ok) throw new Error("We could not create the deck.");
      const deck = (await res.json()) as FlashcardDeck;
      setDecks((current) => [deck, ...current]);
      setCreateOpen(false);
      setDeckTitle("");
      setDeckDescription("");
      await selectDeck(deck);
    } catch (createError) {
      setDeckError(createError instanceof Error ? createError.message : "We could not create the deck.");
    } finally {
      setCreatingDeck(false);
    }
  }

  async function handleAddCard(event: React.FormEvent) {
    event.preventDefault();
    if (!activeDeck) return;
    if (!front.trim() || !back.trim()) {
      setCardError("Add both the front and the back of the card.");
      return;
    }
    setAddingCard(true);
    setCardError("");
    try {
      const res = await apiFetch("/api/study/flashcards", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ deck_id: activeDeck.id, front: front.trim(), back: back.trim() }),
      });
      if (!res.ok) throw new Error("We could not add the card.");
      setAddCardOpen(false);
      setFront("");
      setBack("");
      await loadCards(activeDeck);
    } catch (addError) {
      setCardError(addError instanceof Error ? addError.message : "We could not add the card.");
    } finally {
      setAddingCard(false);
    }
  }

  async function handleDeleteCard() {
    if (!cardToDelete || !activeDeck) return;
    setDeletingCard(true);
    try {
      const res = await apiFetch(`/api/study/flashcards/${cardToDelete.id}`, { method: "DELETE" });
      if (!res.ok) throw new Error("We could not delete the card.");
      setCards((current) => current.filter((card) => card.id !== cardToDelete.id));
      setDueCards((current) => current.filter((card) => card.id !== cardToDelete.id));
      setCardToDelete(null);
    } catch (deleteError) {
      setError(deleteError instanceof Error ? deleteError.message : "We could not delete the card.");
      setCardToDelete(null);
    } finally {
      setDeletingCard(false);
    }
  }

  function startReview() {
    if (dueCards.length === 0) return;
    setReviewCards(dueCards);
    setReviewIndex(0);
    setShowBack(false);
    setReviewedCount(0);
    setReviewError("");
    setReviewMode(true);
  }

  async function reviewCard(quality: 1 | 4 | 5) {
    const card = reviewCards[reviewIndex];
    if (!card || reviewing) return;
    setReviewing(true);
    setReviewError("");
    try {
      const res = await apiFetch(`/api/study/flashcards/${card.id}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ quality }),
      });
      if (!res.ok) throw new Error("We could not save this review. Please try again.");
      setReviewedCount((count) => count + 1);
      setShowBack(false);
      setReviewIndex((index) => index + 1);
    } catch (reviewFailure) {
      setReviewError(
        reviewFailure instanceof Error
          ? reviewFailure.message
          : "We could not save this review. Please try again."
      );
    } finally {
      setReviewing(false);
    }
  }

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="5xl">
          <CardSkeletonGrid count={3} />
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired description="This workspace could not finish loading. Retry to reconnect." />
      </Shell>
    );
  }

  if (reviewMode) {
    const card = reviewCards[reviewIndex];
    const finished = reviewIndex >= reviewCards.length;
    const progress = reviewCards.length
      ? Math.round((reviewIndex / reviewCards.length) * 100)
      : 0;

    return (
      <Shell>
        <PageContainer width="3xl">
          <div className="mb-6 flex items-center justify-between gap-4">
            <Button variant="ghost" size="sm" onClick={() => setReviewMode(false)}>
              <ArrowLeftIcon size={16} />
              Exit review
            </Button>
            <p className="text-sm text-muted">
              {finished
                ? `${reviewedCount} ${reviewedCount === 1 ? "card" : "cards"} reviewed`
                : `Card ${reviewIndex + 1} of ${reviewCards.length}`}
            </p>
          </div>

          <div className="mb-6">
            <div
              className="h-1.5 w-full overflow-hidden rounded-full bg-surface"
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={progress}
              aria-label="Review progress"
            >
              <div
                className="h-full rounded-full bg-blue-fill transition-all duration-300 motion-reduce:transition-none"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>

          {reviewError ? (
            <Alert tone="error" className="mb-5">
              {reviewError}
            </Alert>
          ) : null}

          {finished ? (
            <div className="rounded-xl border border-border bg-surface p-8 text-center">
              <div className="mx-auto mb-5 flex h-12 w-12 items-center justify-center rounded-lg bg-blue-light/25 text-blue-deep">
                <CheckCircleIcon size={24} />
              </div>
              <h1 className="font-editorial text-2xl font-semibold text-ink">Review complete</h1>
              <p className="mx-auto mt-2 max-w-sm text-sm leading-relaxed text-muted">
                You reviewed {reviewedCount} {reviewedCount === 1 ? "card" : "cards"}. The spacing
                schedule has been updated for each card.
              </p>
              <div className="mt-6 flex flex-wrap justify-center gap-3">
                <Button variant="secondary" onClick={() => setReviewMode(false)}>
                  Back to deck
                </Button>
                {activeDeck ? (
                  <Button
                    onClick={() => {
                      void loadCards(activeDeck);
                      setReviewMode(false);
                    }}
                  >
                    <RotateIcon size={16} />
                    Check due cards
                  </Button>
                ) : null}
              </div>
            </div>
          ) : card ? (
            <div className="rounded-xl border border-border bg-surface p-6 shadow-sm sm:p-8">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-muted">
                {showBack ? "Answer" : "Prompt"}
              </p>
              <div className="flex min-h-56 items-center justify-center py-8 text-center">
                <p className="max-w-xl whitespace-pre-wrap font-editorial text-2xl leading-snug text-ink">
                  {showBack ? card.back : card.front}
                </p>
              </div>

              {!showBack ? (
                <div className="flex justify-center">
                  <Button size="lg" onClick={() => setShowBack(true)}>
                    Show answer
                  </Button>
                </div>
              ) : (
                <div>
                  <p className="mb-3 text-center text-xs text-muted">
                    How well did you recall this card?
                  </p>
                  <div className="grid gap-2 sm:grid-cols-3">
                    <Button
                      variant="danger"
                      onClick={() => void reviewCard(1)}
                      loading={reviewing}
                      className="w-full"
                    >
                      Again
                    </Button>
                    <Button
                      variant="success"
                      onClick={() => void reviewCard(4)}
                      loading={reviewing}
                      className="w-full"
                    >
                      Good
                    </Button>
                    <Button
                      onClick={() => void reviewCard(5)}
                      loading={reviewing}
                      className="w-full"
                    >
                      Easy
                    </Button>
                  </div>
                  <p className="mt-3 text-center text-[11px] text-muted">
                    Again repeats soon · Good follows the schedule · Easy lengthens the interval
                  </p>
                </div>
              )}
            </div>
          ) : null}
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="5xl">
        <PageHeader
          eyebrow="Study"
          title="Flashcards"
          description="Build decks from your courses and review them with spaced repetition. Due cards are scheduled from your recall ratings."
          meta={
            !loading ? (
              <p className="text-sm text-muted">
                {decks.length} {decks.length === 1 ? "deck" : "decks"}
              </p>
            ) : null
          }
          actions={
            <Button onClick={() => setCreateOpen(true)}>
              <PlusIcon size={17} />
              New deck
            </Button>
          }
        />

        {error ? (
          <Alert tone="error" title="Flashcards unavailable" className="mb-6">
            <div className="flex flex-wrap items-center gap-3">
              <span>{error}</span>
              <button
                type="button"
                onClick={retryLoad}
                className="font-semibold underline underline-offset-4 hover:text-blue-deep"
              >
                Try again
              </button>
            </div>
          </Alert>
        ) : null}

        {loading ? (
          <CardSkeletonGrid count={3} />
        ) : decks.length === 0 ? (
          <EmptyState
            icon={<CardsIcon size={22} />}
            title="No flashcard decks yet"
            description="Create a deck for a course or topic, then add cards to start reviewing."
            action={
              <Button onClick={() => setCreateOpen(true)}>
                <PlusIcon size={17} />
                Create your first deck
              </Button>
            }
          />
        ) : !activeDeck ? (
          <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {decks.map((deck) => (
              <li key={deck.id}>
                <button
                  type="button"
                  onClick={() => void selectDeck(deck)}
                  className="flex h-full w-full flex-col rounded-xl border border-border bg-surface p-5 text-left transition-colors hover:border-blue/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
                >
                  <div className="mb-4 flex items-start justify-between gap-3">
                     <span className="flex h-9 w-9 items-center justify-center rounded-md bg-surface-secondary text-blue-deep">
                      <CardsIcon size={18} />
                    </span>
                    <Badge tone={deck.is_ai_generated ? "neutral" : "outline"}>
                      {deck.is_ai_generated ? "AI-assisted" : "Manual"}
                    </Badge>
                  </div>
                  <h2 className="font-editorial text-lg font-semibold leading-snug text-ink">
                    {deck.title}
                  </h2>
                  <p className="mt-1 line-clamp-2 flex-1 text-sm leading-relaxed text-muted">
                    {deck.description || "No description"}
                  </p>
                  <span className="mt-4 flex items-center gap-1 text-xs font-semibold text-blue-deep">
                    Open deck
                    <ArrowRightIcon size={14} />
                  </span>
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <div>
            <div className="mb-6 flex flex-col gap-3 rounded-xl border border-border bg-surface p-5 sm:flex-row sm:items-center sm:justify-between">
              <div className="min-w-0">
                <button
                  type="button"
                  onClick={() => setActiveDeck(null)}
                  className="mb-1 inline-flex items-center gap-1.5 text-xs font-medium text-muted transition-colors hover:text-ink"
                >
                  <ArrowLeftIcon size={14} />
                  All decks
                </button>
                <h2 className="font-editorial text-2xl font-semibold text-ink">{activeDeck.title}</h2>
                <p className="mt-0.5 text-sm text-muted">
                  {cards.length} {cards.length === 1 ? "card" : "cards"} · {dueCards.length} due
                  {activeDeck.description ? ` · ${activeDeck.description}` : ""}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button variant="secondary" onClick={() => setAddCardOpen(true)}>
                  <PlusIcon size={16} />
                  Add card
                </Button>
                <Button onClick={startReview} disabled={dueCards.length === 0 || cardsLoading}>
                  <PlayIcon size={16} />
                  Review due cards
                </Button>
              </div>
            </div>

            {dueCards.length === 0 && cards.length > 0 ? (
              <Alert tone="success" className="mb-6">
                No cards are due right now. Add new cards or come back when the next review is
                scheduled.
              </Alert>
            ) : null}

            {cardsLoading ? (
              <CardSkeletonGrid count={2} />
            ) : cards.length === 0 ? (
              <EmptyState
                icon={<CardsIcon size={22} />}
                title="This deck is empty"
                description="Add your first card with a prompt on the front and the answer on the back."
                action={
                  <Button onClick={() => setAddCardOpen(true)}>
                    <PlusIcon size={17} />
                    Add your first card
                  </Button>
                }
              />
            ) : (
              <ul className="space-y-3">
                {cards.map((card) => {
                  const isDue = dueCards.some((due) => due.id === card.id);
                  return (
                    <li key={card.id} className="rounded-xl border border-border bg-surface p-5">
                      <div className="flex items-start justify-between gap-4">
                        <div className="min-w-0 flex-1">
                          <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                            Front
                          </p>
                          <p className="mt-1 whitespace-pre-wrap text-sm font-medium text-ink">
                            {card.front}
                          </p>
                          <p className="mt-3 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                            Back
                          </p>
                          <p className="mt-1 whitespace-pre-wrap text-sm text-muted">{card.back}</p>
                        </div>
                        <div className="flex shrink-0 flex-col items-end gap-2">
                          <Badge tone={isDue ? "warm" : "neutral"}>
                            {isDue ? "Due now" : "Scheduled"}
                          </Badge>
                          <button
                            type="button"
                            onClick={() => setCardToDelete(card)}
                            aria-label="Delete card"
                            className="flex h-8 w-8 items-center justify-center rounded-md text-muted transition-colors hover:bg-orange-fill-hover/15 hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
                          >
                            <TrashIcon size={15} />
                          </button>
                        </div>
                      </div>
                      <p className="mt-4 text-xs text-muted">
                        {card.repeat_count} {card.repeat_count === 1 ? "review" : "reviews"} ·{" "}
                        {card.lapses} {card.lapses === 1 ? "lapse" : "lapses"} ·{" "}
                        {card.next_review_at
                          ? `Next review ${formatDate(card.next_review_at)}`
                          : "Due now"}
                      </p>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        )}
      </PageContainer>

      <Dialog
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="New flashcard deck"
        description="Group cards by course or topic so reviews stay focused."
        size="md"
      >
        <form onSubmit={handleCreateDeck} noValidate className="space-y-5">
          <Field id="deck-title" label="Deck title" required error={deckError}>
            {(props) => (
              <input
                {...props}
                data-autofocus
                value={deckTitle}
                onChange={(event) => {
                  setDeckTitle(event.target.value);
                  if (deckError) setDeckError("");
                }}
                className={inputClasses}
                placeholder="e.g. Calculus derivatives"
                autoComplete="off"
              />
            )}
          </Field>
          <Field id="deck-description" label="Description" hint="Optional.">
            {(props) => (
              <textarea
                {...props}
                value={deckDescription}
                onChange={(event) => setDeckDescription(event.target.value)}
                rows={3}
                className={inputClasses}
              />
            )}
          </Field>
          <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:justify-end">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setCreateOpen(false)}
              disabled={creatingDeck}
            >
              Cancel
            </Button>
            <Button type="submit" loading={creatingDeck}>
              Create deck
            </Button>
          </div>
        </form>
      </Dialog>

      <Dialog
        open={addCardOpen}
        onClose={() => setAddCardOpen(false)}
        title="Add card"
        description={activeDeck ? `Add a card to “${activeDeck.title}”.` : undefined}
        size="md"
      >
        <form onSubmit={handleAddCard} noValidate className="space-y-5">
          <Field id="card-front" label="Front" required error={cardError}>
            {(props) => (
              <textarea
                {...props}
                data-autofocus
                value={front}
                onChange={(event) => {
                  setFront(event.target.value);
                  if (cardError) setCardError("");
                }}
                rows={3}
                className={inputClasses}
                placeholder="The prompt or question"
              />
            )}
          </Field>
          <Field id="card-back" label="Back" required>
            {(props) => (
              <textarea
                {...props}
                value={back}
                onChange={(event) => {
                  setBack(event.target.value);
                  if (cardError) setCardError("");
                }}
                rows={3}
                className={inputClasses}
                placeholder="The answer or explanation"
              />
            )}
          </Field>
          <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:justify-end">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setAddCardOpen(false)}
              disabled={addingCard}
            >
              Cancel
            </Button>
            <Button type="submit" loading={addingCard}>
              Add card
            </Button>
          </div>
        </form>
      </Dialog>

      <ConfirmDialog
        open={Boolean(cardToDelete)}
        onClose={() => setCardToDelete(null)}
        onConfirm={() => void handleDeleteCard()}
        title="Delete card"
        description="This card and its review schedule will be removed. This cannot be undone."
        confirmLabel="Delete card"
        loading={deletingCard}
      />
    </Shell>
  );
}
