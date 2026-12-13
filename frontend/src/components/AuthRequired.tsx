import Link from "next/link";
import { PageContainer } from "@/components/PageHeader";
import { LinkButton } from "@/components/Button";
import { LockIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";

export function AuthRequired({
  title = "ميزة تتطلب حساباً",
  description,
}: {
  title?: string;
  description: string;
}) {
  const { isGuest } = useAuth();

  return (
    <PageContainer width="3xl">
      <div className="flex flex-col items-center rounded-xl border border-border bg-white px-6 py-16 text-center">
        <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-lg bg-surface-secondary text-blue-deep">
          <LockIcon size={22} />
        </div>
        <h1 className="font-editorial text-2xl font-semibold text-ink">{title}</h1>
        <p className="mt-3 max-w-sm text-sm leading-relaxed text-muted">{description}</p>

        {isGuest && (
          <>
            <div className="mt-7 flex flex-wrap justify-center gap-3">
              <LinkButton
                href="/register"
                variant="secondary"
                onClick={() => {
                  // Navigation only; account creation is optional
                }}
              >
                إنشاء حساب
              </LinkButton>
              <LinkButton
                href="/discover"
                variant="ghost"
              >
                الاستمرار كضيف
              </LinkButton>
            </div>
          </>
        )}

        {!isGuest && (
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <LinkButton
              href="/register"
              variant="secondary"
            >
              إنشاء حساب
            </LinkButton>
          </div>
        )}

        <p className="mt-6 text-xs text-muted">
          <Link href="/" className="underline underline-offset-4 hover:text-ink">
            العودة إلى الصفحة الرئيسية
          </Link>
        </p>
      </div>
    </PageContainer>
  );
}
