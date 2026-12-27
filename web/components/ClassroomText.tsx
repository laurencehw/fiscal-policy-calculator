import { Fragment, type ReactNode } from "react";
import Link from "next/link";
import { splitSitePaths } from "@/lib/classroom";
import { parsePrompt, type PromptBlock } from "@/lib/prompt";

/** Render classroom prose with internal site paths linked and all other text unchanged. */
export function ClassroomText({ text }: { text: string }) {
  const parts = splitSitePaths(text);
  return (
    <>
      {parts.map((part, i) =>
        part.href ? (
          <Link key={i} href={part.href}>
            {part.text}
          </Link>
        ) : (
          <Fragment key={i}>{part.text}</Fragment>
        ),
      )}
    </>
  );
}

/** A question, a hint or an insight with its paragraphs, lists and formulas. `lead` opens the first paragraph. */
export function ClassroomBlocks({ text, lead }: { text: string; lead?: ReactNode }) {
  const blocks = parsePrompt(text);
  const first = lead && blocks[0]?.t === "p" ? blocks[0] : null;
  return (
    <>
      {lead ? (
        <p>
          {lead} {first ? <ClassroomText text={first.text} /> : null}
        </p>
      ) : null}
      <Blocks blocks={first ? blocks.slice(1) : blocks} />
    </>
  );
}

function Blocks({ blocks }: { blocks: PromptBlock[] }) {
  return blocks.map((block, i) => {
    if (block.t === "p") {
      return (
        <p key={i}>
          <ClassroomText text={block.text} />
        </p>
      );
    }
    if (block.t === "lines") {
      return (
        <p key={i} className="setapart">
          {block.lines.map((line, j) => (
            <span key={j}>
              <ClassroomText text={line} />
            </span>
          ))}
        </p>
      );
    }
    const List = block.kind === "number" ? "ol" : "ul";
    return (
      <List key={i} className={block.kind === "letter" ? "lettered" : undefined}>
        {block.items.map((item, j) => {
          const [start, ...rest] = item.blocks;
          return (
            <li key={j}>
              {block.kind === "letter" ? <span>{item.mark}</span> : null}
              <div>
                {start.t === "p" ? <ClassroomText text={start.text} /> : null}
                <Blocks blocks={rest} />
              </div>
            </li>
          );
        })}
      </List>
    );
  });
}
