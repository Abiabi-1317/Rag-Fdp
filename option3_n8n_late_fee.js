// ============================================================
// Mini project, Option 3 answer: late_fee tool for n8n (JavaScript)
// ------------------------------------------------------------
// This is NOT a Python program. It is pasted into n8n in the browser.
//
// Steps in n8n:
//   1. Add a "Code Tool" to the AI Agent node.
//   2. Name        : late_fee
//   3. Description : Calculate the tuition late fee. Input: the number
//                    of days late, as a number only.
//   4. Language    : JavaScript
//   5. Paste the code below.
//
// The description is what the agent reads to decide WHEN to use the
// tool - exactly like the docstring of a Python @tool.
//
// Tested with Node.js, including inputs like "7", "7 days" and "abc".
// ============================================================

// n8n passes the agent's input to the Code Tool as the variable "query"
const days = parseInt(query, 10);                 // "7" or "7 days" -> 7
if (isNaN(days) || days < 0) {                    // not a number, or negative
  return "Error: give the number of days late as a whole number.";
}
const fee = Math.min(days * 100, 1500);           // Rs. 100 per day, maximum Rs. 1,500
const note = days * 100 > 1500 ? " (capped at the maximum of Rs. 1,500)" : "";
return `Late fee for ${days} day(s): Rs. ${fee}${note}.`;
