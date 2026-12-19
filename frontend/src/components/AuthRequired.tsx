import { PageContainer } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LockIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";

/**
 * Neutral fallback for a workspace that could not finish loading.
 *
 * AUTH_DISABLED_TEMPORARILY: the student experience never asks for an account.
 * This component remains as a defensive state for a failed demo bootstrap and
 * offers a retry instead of registration or sign-in links.
 */
export function AuthRequired({
  title = "Workspace unavailable",
  description,
}: {
  title?: string;
  description: string;
}) {
  const { retryDemoSession } = useAuth();
  const usesAccountCopy = /sign in|log in|login|register|account/i.test(
    `${title} ${description}`,
  );

  return (
    <PageContainer width="3xl">
      <div className="flex flex-col items-center rounded-xl border border-border bg-surface px-6 py-16 text-center">
        <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-lg bg-surface-secondary text-blue">
          <LockIcon size={22} />
        </div>
        <h1 className="font-editorial text-2xl font-semibold text-ink">
          {usesAccountCopy ? "Workspace unavailable" : title}
        </h1>
        <p className="mt-3 max-w-sm text-sm leading-relaxed text-muted">
          {usesAccountCopy
            ? "We could not prepare this part of your demo workspace. Retry to reconnect."
            : description}
        </p>
        <div className="mt-7">
          <Button onClick={() => void retryDemoSession()}>Try again</Button>
        </div>
      </div>
    </PageContainer>
  );
}
