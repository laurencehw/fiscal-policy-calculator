import { CONTACT_EMAIL } from "./site";

export function contactParagraphs(): string[] {
  return [
    "I maintain the Fiscal Policy Calculator alone, as a personal research project alongside teaching. Please write if a score looks wrong, if there is a published figure I should check against, or if you have a question about a classroom assignment or the methods. If a number on the site disagrees with a published document, it helps if you name both the page and the document.",
    "The figures here are not official scores from the Congressional Budget Office, the Joint Committee on Taxation or the Treasury, and an email reply is not one either.",
    "The site has no comment form and no accounts. The project is not a business, takes no payments, and has no office or postal address.",
  ];
}

export function contactText(): string {
  return ["Contact", `Email ${CONTACT_EMAIL}.`, ...contactParagraphs()].join(" ");
}

export function privacyParagraphs(): string[] {
  return [
    "You do not need an account to use the Fiscal Policy Calculator, and it does not sell personal information. The pages hold estimates computed nightly from public budget data, and opening one is an ordinary request for a web page.",
    "Four pages send what you enter to this site's scoring engine, a separate server that I run: Tailor (the policy settings you choose), Generations (the rates you set), Classroom (an answer you check) and Ask (your question). The engine scores the request and does not store it.",
    "Ask also sends your question to Anthropic, whose model answers it. The question is not stored by this site, and Anthropic's own terms cover how Anthropic handles it. Please do not put secrets, account numbers or anyone else's personal information in a question.",
    "Ask has caps on what it may cost in a day and in a month, and a limit per visitor. The counters behind them exist only to keep the site running. They do not build a profile, and they are not linked to your name, which the site never asks for.",
    "Classroom saves your progress in the browser on the computer you are using, and clearing that browser's storage clears it. The site does not receive a class roster.",
    "The site loads no analytics or tracking script, and it does not count page views in your browser.",
    "To keep the site up, the host may record for a short time which address asked for which page, as any host does. Those logs are not used to build a marketing list. There is no advertising on the site.",
    `The author is Laurence Wilse-Samson, ${CONTACT_EMAIL}. This page is the whole privacy policy. There is no separate company and no postal address.`,
  ];
}

export function privacyText(): string {
  return ["Privacy", ...privacyParagraphs()].join(" ");
}
