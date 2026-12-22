import { Icon, type IconName } from "./Icon";

interface ActionRowProps {
  icon: IconName;
  label: string;
  danger?: boolean;
  onPress: () => void;
}

export function ActionRow({ icon, label, danger = false, onPress }: ActionRowProps) {
  return (
    <li>
      <button
        type="button"
        onClick={onPress}
        className={`flex min-h-[50px] w-full cursor-pointer items-center justify-between gap-3 px-4 text-left text-[17px] transition-colors duration-150 hover:bg-line active:bg-line ${
          danger ? "text-danger" : "text-ink"
        }`}
      >
        {label}
        <Icon name={icon} size={22} />
      </button>
    </li>
  );
}
