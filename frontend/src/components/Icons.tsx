import * as React from "react";

export interface IconProps extends React.SVGProps<SVGSVGElement> {
  size?: number;
}

function Icon({ size = 20, children, ...props }: IconProps & { children: React.ReactNode }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      {...props}
    >
      {children}
    </svg>
  );
}

export function DashboardIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="3" width="7" height="7" rx="1.5" />
      <rect x="3" y="14" width="7" height="7" rx="1.5" />
      <rect x="14" y="14" width="7" height="7" rx="1.5" />
    </Icon>
  );
}

export function BookIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5V5.5Z" />
      <path d="M4 20.5A2.5 2.5 0 0 1 6.5 18H20v3H6.5A2.5 2.5 0 0 1 4 20.5Z" />
    </Icon>
  );
}

export function LibraryIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 4h4v16H4z" />
      <path d="M10 4h4v16h-4z" />
      <path d="m16.4 5.4 3.4-1 3.2 15.2-3.4 1z" transform="translate(-1.5 0)" />
    </Icon>
  );
}

export function CompassIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="12" r="9" />
      <path d="m15.5 8.5-2 5-5 2 2-5 5-2Z" />
    </Icon>
  );
}

export function NotebookIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M6 3h13a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z" />
      <path d="M4 17h16" />
      <path d="M8 7h8M8 11h6" />
    </Icon>
  );
}

export function CardsIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="6" y="4" width="14" height="14" rx="2" />
      <path d="M4 8v10a2 2 0 0 0 2 2h10" />
      <path d="M10 8h6M10 12h4" />
    </Icon>
  );
}

export function ClipboardIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="5" y="4" width="14" height="17" rx="2" />
      <path d="M9 4.5V3h6v1.5" />
      <path d="m8.5 13 2 2 4.5-4.5" />
    </Icon>
  );
}

export function ChartIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 20h18" />
      <path d="M6 16v-5M11 16V7M16 16v-8M21 16v-3" />
    </Icon>
  );
}

export function FolderIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z" />
    </Icon>
  );
}

export function SettingsIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.6V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.6-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.6-1 1.7 1.7 0 0 0-.3-1.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.9.3h.1a1.7 1.7 0 0 0 1-1.6V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.6 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.9v.1a1.7 1.7 0 0 0 1.6 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.6 1Z" />
    </Icon>
  );
}

export function MenuIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 7h16M4 12h16M4 17h16" />
    </Icon>
  );
}

export function CloseIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="m6 6 12 12M18 6 6 18" />
    </Icon>
  );
}

export function ChevronRightIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="m9 6 6 6-6 6" />
    </Icon>
  );
}

export function ChevronLeftIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="m15 6-6 6 6 6" />
    </Icon>
  );
}

export function ChevronDownIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="m6 9 6 6 6-6" />
    </Icon>
  );
}

export function PlusIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 5v14M5 12h14" />
    </Icon>
  );
}

export function SearchIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="11" cy="11" r="7" />
      <path d="m20 20-3.5-3.5" />
    </Icon>
  );
}

export function UploadIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 16V4" />
      <path d="m7 9 5-5 5 5" />
      <path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" />
    </Icon>
  );
}

export function MessageIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M21 12a8 8 0 0 1-8 8H5l-2 2V12a8 8 0 0 1 8-8h2a8 8 0 0 1 8 8Z" />
      <path d="M8 11h8M8 15h5" />
    </Icon>
  );
}

export function ArrowRightIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 12h16M14 6l6 6-6 6" />
    </Icon>
  );
}

export function ArrowLeftIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M20 12H4M10 6l-6 6 6 6" />
    </Icon>
  );
}

export function CheckIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="m5 12 4.5 4.5L19 7" />
    </Icon>
  );
}

export function CheckCircleIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="12" r="9" />
      <path d="m8 12 2.5 2.5L16 9" />
    </Icon>
  );
}

export function AlertIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 3 2.5 20h19L12 3Z" />
      <path d="M12 9v5M12 17.5v.01" />
    </Icon>
  );
}

export function InfoIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v5M12 8v.01" />
    </Icon>
  );
}

export function ClockIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </Icon>
  );
}

export function FileTextIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M6 3h8l4 4v14H6V3Z" />
      <path d="M14 3v5h5M9 12h6M9 16h6" />
    </Icon>
  );
}

export function PinIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="m9 4 6 0-.5 5 3 3H6.5l3-3L9 4Z" />
      <path d="M12 12v8" />
    </Icon>
  );
}

export function TrashIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13" />
      <path d="M10 11v5M14 11v5" />
    </Icon>
  );
}

export function EditIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 20h9" />
      <path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L8 18l-4 1 1-4 11.5-11.5Z" />
    </Icon>
  );
}

export function LogOutIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
      <path d="M16 17l5-5-5-5M21 12H9" />
    </Icon>
  );
}

export function UserIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21a8 8 0 0 1 16 0" />
    </Icon>
  );
}

export function LoaderIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 3a9 9 0 1 0 9 9" />
    </Icon>
  );
}

export function SendIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M21 3 10.5 13.5" />
      <path d="M21 3l-6.5 18-4-7.5L3 9.5 21 3Z" />
    </Icon>
  );
}

export function PlayIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M7 4.5v15l12-7.5-12-7.5Z" />
    </Icon>
  );
}

export function RotateIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
      <path d="M3 3v5h5" />
    </Icon>
  );
}

export function CalculatorIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="5" y="3" width="14" height="18" rx="2" />
      <path d="M8 7h8M8 11h.01M12 11h.01M16 11h.01M8 15h.01M12 15h.01M16 15h.01M8 19h.01M12 19h.01M16 19h.01" />
    </Icon>
  );
}

export function CodeIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="m8 7-5 5 5 5M16 7l5 5-5 5M14 4l-4 16" />
    </Icon>
  );
}

export function LanguagesIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 5h9M8.5 3v2c0 4-2 7-5 8.5" />
      <path d="M5 9c1 3 3 5 6 6" />
      <path d="m13 20 4-11 4 11M14.5 16h5" />
    </Icon>
  );
}

export function FlaskIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M9 3h6M10 3v6L4.5 18a2 2 0 0 0 1.7 3h11.6a2 2 0 0 0 1.7-3L14 9V3" />
      <path d="M7 15h10" />
    </Icon>
  );
}

export function AtomIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="12" r="1" />
      <ellipse cx="12" cy="12" rx="9" ry="4" />
      <ellipse cx="12" cy="12" rx="9" ry="4" transform="rotate(60 12 12)" />
      <ellipse cx="12" cy="12" rx="9" ry="4" transform="rotate(120 12 12)" />
    </Icon>
  );
}

export function TerminalIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <polyline points="4 7 4 4 20 4 20 7" />
      <line x1="9" y1="20" x2="15" y2="20" />
      <line x1="10" y1="8" x2="10" y2="12" />
      <line x1="5" y1="8" x2="7" y2="8" />
      <line x1="12" y1="8" x2="14" y2="8" />
    </Icon>
  );
}

export function BugIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="8" cy="6" r="2" />
      <circle cx="16" cy="6" r="2" />
      <circle cx="12" cy="11" r="4" />
      <line x1="9" y1="15" x2="9.5" y2="15.5" />
      <line x1="15" y1="15" x2="14.5" y2="15.5" />
    </Icon>
  );
}

export function LayoutIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="3" width="7" height="7" rx="1" />
      <rect x="14" y="3" width="7" height="7" rx="1" />
      <rect x="3" y="14" width="7" height="7" rx="1" />
      <rect x="14" y="14" width="7" height="7" rx="1" />
    </Icon>
  );
}

export function PaletteIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="5" r="2" />
      <circle cx="5" cy="12" r="2" />
      <circle cx="19" cy="12" r="2" />
      <circle cx="12" cy="19" r="2" />
      <path d="M3.34 18.86l7.41-7.41a4 4 0 0 1 5.66-5.66l7.41 7.41" />
    </Icon>
  );
}

export function WindowIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="3" width="18" height="18" rx="2" ry="2" />
      <line x1="3" y1="9" x2="21" y2="9" />
      <line x1="9" y1="21" x2="9" y2="9" />
    </Icon>
  );
}

export function GitBranchIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <line x1="18" y1="6" x2="12" y2="12" />
      <line x1="6" y1="18" x2="12" y2="12" />
      <line x1="18" y1="18" x2="12" y2="12" />
      <path d="M3 3v7h2M21 12v2h7M9 21V15h2M12 6V3h7" />
    </Icon>
  );
}

export function DnaIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M7 3c0 6 10 6 10 12M17 3c0 6-10 6-10 12M7 21c0-2 10-2 10-6M17 21c0-2-10-2-10-6" />
      <path d="M9 6h6M9 11h6M9 16h6" />
    </Icon>
  );
}

export function MicIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-6 0Z" />
      <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
      <line x1="12" y1="19" x2="12" y2="22" />
    </Icon>
  );
}

export function MicOffIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M9 9v3a3 3 0 0 0 5.12 2.88M15 9a3 3 0 0 0-5.12-2.88M17 9v3a7 7 0 0 1-10.61 5.63M5 5l14 14" />
    </Icon>
  );
}

export function Volume2Icon(props: IconProps) {
  return (
    <Icon {...props}>
      <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
      <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
      <path d="M19.07 4.93a10 10 0 0 1 0 14.14" />
    </Icon>
  );
}

export function VolumeXIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
      <line x1="23" y1="9" x2="17" y2="15" />
      <line x1="17" y1="9" x2="23" y2="15" />
    </Icon>
  );
}

export function StethoscopeIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M6 3v5a4 4 0 0 0 8 0V3" />
      <path d="M10 12v4a5 5 0 0 0 10 0v-2" />
      <circle cx="20" cy="12" r="2" />
    </Icon>
  );
}

export function LandmarkIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="m3 9 9-6 9 6H3Z" />
      <path d="M5 9v9M9 9v9M15 9v9M19 9v9M3 21h18" />
    </Icon>
  );
}

export function GlobeIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3c2.5 2.5 3.5 5.5 3.5 9s-1 6.5-3.5 9c-2.5-2.5-3.5-5.5-3.5-9s1-6.5 3.5-9Z" />
    </Icon>
  );
}

export function ScrollIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M6 4h11a2 2 0 0 1 2 2v12a2 2 0 0 0 2 2H8a2 2 0 0 1-2-2V4Z" />
      <path d="M6 4a2 2 0 0 0-2 2v1h2M9 8h6M9 12h6M9 16h4" />
    </Icon>
  );
}

export function BrainIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M9.5 4.5A3 3 0 0 0 4 6.8a3.2 3.2 0 0 0-1 5.7A3.3 3.3 0 0 0 5.5 18 3 3 0 0 0 11 19V5.5a3 3 0 0 0-1.5-1Z" />
      <path d="M14.5 4.5A3 3 0 0 1 20 6.8a3.2 3.2 0 0 1 1 5.7 3.3 3.3 0 0 1-2.5 5.5 3 3 0 0 1-5.5 1V5.5a3 3 0 0 1 1.5-1Z" />
      <path d="M11 9H8.5M13 14h2.5" />
    </Icon>
  );
}

export function UsersIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="9" cy="8" r="3.5" />
      <path d="M2.5 21a6.5 6.5 0 0 1 13 0" />
      <path d="M16 4.5a3.5 3.5 0 0 1 0 7M18 14.5a6.5 6.5 0 0 1 3.5 6.5" />
    </Icon>
  );
}

export function ScaleIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 3v18M7 21h10M5 7h14M12 3l-7 4 3 6h8l3-6-7-4Z" />
      <path d="M5 13a3 3 0 0 0 6 0M13 13a3 3 0 0 0 6 0" />
    </Icon>
  );
}

export function CoinsIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <ellipse cx="12" cy="6" rx="8" ry="3" />
      <path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6" />
      <path d="M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6" />
    </Icon>
  );
}

export function BriefcaseIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="7" width="18" height="13" rx="2" />
      <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18" />
    </Icon>
  );
}

export function ReceiptIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M5 3v18l2-1.5L9 21l2-1.5L13 21l2-1.5L17 21l2-1.5V3l-2 1.5L15 3l-2 1.5L11 3 9 4.5 7 3 5 4.5V3Z" />
      <path d="M9 8h6M9 12h6M9 16h3" />
    </Icon>
  );
}

export function ActivityIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 12h4l2.5-6 5 12 2.5-6h4" />
    </Icon>
  );
}

export function PenLineIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 20h9" />
      <path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5Z" />
    </Icon>
  );
}

export function FlagIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M5 21V4M5 4h11l-1.5 4L16 12H5" />
    </Icon>
  );
}

export function LockIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="4" y="10" width="16" height="11" rx="2" />
      <path d="M8 10V7a4 4 0 0 1 8 0v3M12 15v2" />
    </Icon>
  );
}

export function MailIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="5" width="18" height="14" rx="2" />
      <path d="m3.5 6.5 8.5 6 8.5-6" />
    </Icon>
  );
}

export function GraduationIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="m2 9 10-5 10 5-10 5L2 9Z" />
      <path d="M6 11v4c0 1.5 3 3 6 3s6-1.5 6-3v-4M22 9v6" />
    </Icon>
  );
}

export function ImageIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="3" width="18" height="18" rx="2" ry="2" />
      <circle cx="8.5" cy="8.5" r="1.5" />
      <path d="M21 15v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V3" />
    </Icon>
  );
}

export function VideoIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <polygon points="15 4 9 20 15 4" />
      <path d="M11 4H8a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h7" />
    </Icon>
  );
}

export function SparkIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M18.4 5.6l-2.8 2.8M8.4 15.6l-2.8 2.8" />
    </Icon>
  );
}

export function CopyIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
      <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
    </Icon>
  );
}

export function RefreshCwIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M1 4v6a1 1 0 0 0 1 1h6" />
      <path d="M23 20v-6a1 1 0 0 0-1-1h-6" />
      <path d="M20.49 9A9 9 0 0 0 5.64 5.64L1 10m22 4l-4.64-4.36A9 9 0 0 1 12.51 3" />
    </Icon>
  );
}

export function StopIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="6" y="6" width="12" height="12" rx="2" />
    </Icon>
  );
}

export function AttachIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 0 5.66-5.66l-9.19 9.19a2 2 0 0 1-2.83-2.83l9.19-9.19a4 4 0 0 0 5.66 5.66l-9.19 9.19a6 6 0 0 1 8.49 8.49l9.19-9.19a2 2 0 0 1 2.83 2.83z" />
      <line x1="12" y1="2" x2="12" y2="22" />
    </Icon>
  );
}

export function MonitorIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="4" width="18" height="12" rx="2" />
      <path d="M8 20h8M12 16v4" />
    </Icon>
  );
}

export function RulerIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 3h16a1 1 0 0 1 1 1v2a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z" />
      <path d="M4 8h16M4 13h16M8 3v3M13 3v3M18 3v3" />
      <path d="M6 3v5M11 3v5M16 3v5" />
    </Icon>
  );
}

export function DraftingIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="4" y="4" width="16" height="16" rx="2" />
      <line x1="6" y1="6" x2="18" y2="6" />
      <line x1="6" y1="10" x2="14" y2="10" />
      <line x1="6" y1="14" x2="10" y2="14" />
      <line x1="6" y1="18" x2="6" y2="18" />
      <path d="M18 18l-2-2" />
    </Icon>
  );
}

export function BlueprintIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <path d="M6 6h12M6 10h12M6 14h12M6 18h12M3 9h18M3 13h18M3 17h18" strokeWidth="0.5" />
    </Icon>
  );
}

export function StructuralIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 20h16L12 4Z" />
      <path d="M4 20h4M12 20h4M8 12l4-4M16 12l-4-4" />
    </Icon>
  );
}

export function CircuitIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2Z" />
      <path d="M12 8V4M12 16V20M8 12H4M20 12H16" />
      <circle cx="12" cy="12" r="2" />
    </Icon>
  );
}

export function GearIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="12" r="3" />
      <path d="M9.5 5.5a1 1 0 0 1 .7.3l1.5.5L12 7v1.5l.5 1.5a1 1 0 0 1-.3.7L11.5 10H10l-.5 1.5a1 1 0 0 1-.7.3L8 11h-1.5l-.5-1.5a1 1 0 0 1-.3-.7L6 10V7l1.5-.5a1 1 0 0 1 .7-.3L8 5h1.5l.5-1.5a1 1 0 0 1 .7-.3Z" />
    </Icon>
  );
}

export function PiIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M2 12h20M6 4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v2H6ZM6 12a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8H6Z" />
    </Icon>
  );
}

export function SigmaIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 4h16v2H4zM4 20h16v2H4zM10 8l2 8 2-8" />
    </Icon>
  );
}

export function IntegralIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 4a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V4zM7 10l3-3-3-3M13 10l3-3-3-3" />
    </Icon>
  );
}

export function CoordinatePlaneIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 12h18M12 3v18M6 12h2M14 12h2M12 6v2M12 14v2" strokeLinecap="round" />
      <path d="M5 9.5L12 4l7 5.5M12 20l-3-3L9 20" strokeLinecap="round" strokeLinejoin="round" />
    </Icon>
  );
}

export function GraphLineIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 12h18M12 3v18M4 7l4 4 4-4 4 4 4-4" strokeLinecap="round" strokeLinejoin="round" />
    </Icon>
  );
}

export function HeatmapIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="3" width="4" height="4" />
      <rect x="9" y="3" width="4" height="4" />
      <rect x="15" y="3" width="4" height="4" />
      <rect x="3" y="9" width="4" height="4" />
      <rect x="9" y="9" width="4" height="4" />
      <rect x="15" y="9" width="4" height="4" />
      <rect x="3" y="15" width="4" height="4" />
      <rect x="9" y="15" width="4" height="4" />
      <rect x="15" y="15" width="4" height="4" />
    </Icon>
  );
}

export function BarChartIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="3" width="2" height="10" rx="1" />
      <rect x="7" y="7" width="2" height="6" rx="1" />
      <rect x="11" y="5" width="2" height="8" rx="1" />
      <rect x="15" y="1" width="2" height="12" rx="1" />
    </Icon>
  );
}

export function DataTableIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="3" width="18" height="14" rx="2" />
      <path d="M3 7h18M3 11h18" strokeWidth="0.5" />
      <line x1="9" y1="3" x2="9" y2="17" strokeWidth="0.5" />
      <line x1="15" y1="3" x2="15" y2="17" strokeWidth="0.5" />
    </Icon>
  );
}

export function ScatterIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="5" cy="5" r="1" />
      <circle cx="11" cy="7" r="1" />
      <circle cx="7" cy="11" r="1" />
      <circle cx="13" cy="13" r="1" />
      <circle cx="17" cy="9" r="1" />
      <circle cx="9" cy="15" r="1" />
    </Icon>
  );
}

export function VectorIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 12h14l4 3l-4 3h-14" strokeLinecap="round" strokeLinejoin="round" markerEnd="url(#vector-arrow)" />
      <defs>
        <marker id="vector-arrow" markerWidth="10" markerHeight="7" refX="0" refY="3.5" orient="auto">
          <polygon points="0 0, 10 3.5, 0 7" fill="currentColor" />
        </marker>
      </defs>
    </Icon>
  );
}

export function WaveIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 12 Q 7 4 11 12 T 19 12 T 27 12" fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" />
    </Icon>
  );
}

export function GridIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 4h16v16H4z" fill="none" stroke="currentColor" />
      <path d="M4 8h16M4 12h16M4 16h16M8 4v16M12 4v16M16 4v16" stroke="currentColor" strokeWidth="0.5" />
    </Icon>
  );
}

export function ExperimentIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M8 4h8l1 4h-10z" />
      <rect x="6" y="9" width="12" height="4" rx="2" />
      <line x1="9" y1="14" x2="15" y2="14" />
      <circle cx="12" cy="18" r="2" />
    </Icon>
  );
}

export function ForceIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M5 12h10M15 8l-2 4l2 4" strokeLinecap="round" strokeLinejoin="round" />
    </Icon>
  );
}

export function MoleculeIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="6" cy="6" r="2" />
      <circle cx="14" cy="6" r="2" />
      <circle cx="10" cy="14" r="2" />
      <path d="M8 8M12 8M8 12M12 12M8 12" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" />
      <line x1="8" y1="8" x2="12" y2="8" />
      <line x1="12" y1="8" x2="10" y2="12" />
      <line x1="10" y1="12" x2="8" y2="8" />
    </Icon>
  );
}

export function BondIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <line x1="6" y1="6" x2="18" y2="6" stroke="currentColor" strokeLinecap="round" />
      <line x1="6" y1="18" x2="18" y2="18" stroke="currentColor" strokeLinecap="round" />
      <line x1="6" y1="6" x2="6" y2="18" stroke="currentColor" strokeLinecap="round" />
      <line x1="18" y1="6" x2="18" y2="18" stroke="currentColor" strokeLinecap="round" />
      <circle cx="6" cy="6" r="2" fill="currentColor" />
      <circle cx="18" cy="6" r="2" fill="currentColor" />
      <circle cx="6" cy="18" r="2" fill="currentColor" />
      <circle cx="18" cy="18" r="2" fill="currentColor" />
    </Icon>
  );
}

export function ReactionIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="6" cy="12" r="2" />
      <circle cx="14" cy="12" r="2" />
      <path d="M8 12h6" stroke="currentColor" strokeLinecap="round" />
      <path d="M10 10l2 2M10 14l2-2" stroke="currentColor" strokeLinecap="round" />
    </Icon>
  );
}

export function BeakerIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 4v10l1 4h10l1-4V4Z" />
      <line x1="4" y1="8" x2="16" y2="8" />
      <path d="M10 6l1 4h-2z" />
    </Icon>
  );
}

export function PeriodicTableIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <path d="M3 7h18M3 11h18M3 15h18M7 3v18M11 3v18M15 3v18" strokeWidth="0.5" />
    </Icon>
  );
}

export function NeuralNodeIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="6" cy="6" r="1.5" fill="currentColor" />
      <circle cx="18" cy="6" r="1.5" fill="currentColor" />
      <circle cx="6" cy="18" r="1.5" fill="currentColor" />
      <circle cx="18" cy="18" r="1.5" fill="currentColor" />
      <circle cx="12" cy="12" r="2" fill="currentColor" />
      <path d="M6 6L12 12M18 6L12 12M6 18L12 12M18 18L12 12" stroke="currentColor" strokeLinecap="round" />
    </Icon>
  );
}

export function ConnectionIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 12h16M12 4v16" stroke="currentColor" strokeLinecap="round" />
      <circle cx="4" cy="12" r="1.5" fill="currentColor" />
      <circle cx="20" cy="12" r="1.5" fill="currentColor" />
      <circle cx="12" cy="4" r="1.5" fill="currentColor" />
      <circle cx="12" cy="20" r="1.5" fill="currentColor" />
    </Icon>
  );
}

export function BrainCircuitIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="8" r="6" stroke="currentColor" strokeLinecap="round" />
      <path d="M12 14v4M8 12h4M16 12h-4" stroke="currentColor" strokeLinecap="round" />
      <circle cx="6" cy="6" r="1" fill="currentColor" />
      <circle cx="18" cy="6" r="1" fill="currentColor" />
      <circle cx="6" cy="18" r="1" fill="currentColor" />
      <circle cx="18" cy="18" r="1" fill="currentColor" />
    </Icon>
  );
}

export function ChipIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <path d="M7 7h10v10H7z" fill="none" />
      <line x1="7" y1="7" x2="17" y2="17" stroke="currentColor" strokeLinecap="round" />
      <line x1="17" y1="7" x2="7" y2="17" stroke="currentColor" strokeLinecap="round" />
    </Icon>
  );
}

export function RobotIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M8 10h8v6H8z" />
      <rect x="7" y="4" width="10" height="6" rx="1" />
      <line x1="9.5" y1="7.5" x2="9.5" y2="7.5" />
      <line x1="14.5" y1="7.5" x2="14.5" y2="7.5" />
    </Icon>
  );
}

const SECTION_ICONS: Record<string, (props: IconProps) => React.ReactElement> = {
  mathematics: CalculatorIcon,
  programming: CodeIcon,
  languages: LanguagesIcon,
  "natural-sciences": FlaskIcon,
  humanities: LandmarkIcon,
  statistics: ChartIcon,
  physics: AtomIcon,
  chemistry: FlaskIcon,
  biology: DnaIcon,
  medicine: StethoscopeIcon,
  engineering: SettingsIcon,
  ai_systems: NeuralNodeIcon,
  history: ScrollIcon,
  geography: GlobeIcon,
  "arabic-language": PenLineIcon,
  "english-language": PenLineIcon,
  "other-languages": GlobeIcon,
  literature: BookIcon,
  philosophy: ScaleIcon,
  psychology: BrainIcon,
  sociology: UsersIcon,
  "political-science": FlagIcon,
  economics: CoinsIcon,
  business: BriefcaseIcon,
  accounting: ReceiptIcon,
  "sports-science": ActivityIcon,
};

export function SectionIcon({ id, ...props }: IconProps & { id: string }) {
  const Component = SECTION_ICONS[id] ?? FolderIcon;
  return <Component {...props} />;
}
