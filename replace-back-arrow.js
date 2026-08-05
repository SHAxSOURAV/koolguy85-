const fs = require('fs');
const path = require('path');

const filesToUpdate = [
  "src/components/verification/VerificationFilterHeader.tsx",
  "src/components/users/UsersFilterHeader.tsx",
  "src/app/(dashboard)/posts/[id]/page.tsx",
  "src/app/(dashboard)/verification/[id]/page.tsx",
  "src/app/(dashboard)/profile/page.tsx",
  "src/app/(dashboard)/legal-info/page.tsx",
  "src/app/(dashboard)/help-support/[id]/page.tsx",
  "src/app/(dashboard)/help-support/page.tsx",
  "src/app/(dashboard)/advertisement/page.tsx",
  "src/app/(dashboard)/advertisement/[id]/page.tsx",
  "src/app/(dashboard)/advertisement/edit/[id]/page.tsx",
  "src/app/(dashboard)/advertisement/create/page.tsx",
];

const imgElement = '<Image src="/back-array.svg" alt="Back" width={16} height={16} className="w-4 h-4" />';

filesToUpdate.forEach(relPath => {
  const fullPath = path.join(__dirname, relPath);
  if (!fs.existsSync(fullPath)) {
    console.log(`File not found: ${fullPath}`);
    return;
  }

  let content = fs.readFileSync(fullPath, 'utf8');
  let changed = false;

  // Replace circular border version
  const circlePattern1 = /<span className="w-8 h-8 rounded-full border border-dark-borderLight flex items-center justify-center text-sm">\s*‹\s*<\/span>/g;
  if (circlePattern1.test(content)) {
    content = content.replace(circlePattern1, `<span className="w-8 h-8 rounded-full border border-dark-borderLight flex items-center justify-center text-sm cursor-pointer hover:bg-dark-borderLight transition-colors">\n          ${imgElement}\n        </span>`);
    changed = true;
  }

  // Replace legal-info version
  const circlePattern2 = /<span \s*className="w-8 h-8 rounded-full border border-dark-borderLight flex items-center justify-center text-sm cursor-pointer hover:bg-dark-borderLight transition-colors" \s*onClick=\{\(\) => \{ if \(isEditing\) setIsEditing\(false\); \}\}\s*>\s*‹\s*<\/span>/g;
  if (circlePattern2.test(content)) {
    content = content.replace(circlePattern2, `<span \n          className="w-8 h-8 rounded-full border border-dark-borderLight flex items-center justify-center text-sm cursor-pointer hover:bg-dark-borderLight transition-colors" \n          onClick={() => { if (isEditing) setIsEditing(false); }}\n        >\n          ${imgElement}\n        </span>`);
    changed = true;
  }

  // Replace basic span version
  const spanPattern = /<span>‹<\/span>/g;
  if (spanPattern.test(content)) {
    content = content.replace(spanPattern, `<span className="w-8 h-8 rounded-full border border-dark-borderLight flex items-center justify-center text-sm cursor-pointer hover:bg-dark-borderLight transition-colors">${imgElement}</span>`);
    changed = true;
  }
  
  // Also check if there's any just plain '‹' in a span that we missed?
  // Let's do a more robust one for the profile/page.tsx or other similar ones
  const anySpanPattern = /<span([^>]*)>\s*‹\s*<\/span>/g;
  if (anySpanPattern.test(content)) {
    content = content.replace(anySpanPattern, (match, attrs) => {
      // If it's already got the image, skip.
      if (match.includes("Image")) return match;
      return `<span${attrs}>\n          ${imgElement}\n        </span>`;
    });
    changed = true;
  }

  if (changed) {
    // Add import if missing
    if (!content.includes('import Image from "next/image"')) {
      // find last import or just after "use client"
      if (content.includes('import ')) {
        content = content.replace(/(import .*?;?\n)/, `$1import Image from "next/image";\n`);
      } else {
        content = `import Image from "next/image";\n` + content;
      }
    }
    fs.writeFileSync(fullPath, content, 'utf8');
    console.log(`Updated: ${relPath}`);
  }
});
