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

const oldSpanOpen1 = '<span className="w-8 h-8 rounded-full border border-dark-borderLight flex items-center justify-center text-sm cursor-pointer hover:bg-dark-borderLight transition-colors">';
const oldSpanOpen2 = `<span 
          className="w-8 h-8 rounded-full border border-dark-borderLight flex items-center justify-center text-sm cursor-pointer hover:bg-dark-borderLight transition-colors" 
          onClick={() => { if (isEditing) setIsEditing(false); }}
        >`;
const oldSpanOpen3 = `<span 
          className="w-8 h-8 rounded-full border border-dark-borderLight flex items-center justify-center text-sm cursor-pointer hover:bg-dark-borderLight transition-colors" 
          onClick={() => { if (view !== "main") setView("main"); }}
        >`;

const newSpanOpen1 = '<span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">';
const newSpanOpen2 = `<span 
          className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity" 
          onClick={() => { if (isEditing) setIsEditing(false); }}
        >`;
const newSpanOpen3 = `<span 
          className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity" 
          onClick={() => { if (view !== "main") setView("main"); }}
        >`;

const oldImg = '<Image src="/back-array.svg" alt="Back" width={16} height={16} className="w-4 h-4" />';
const newImg = '<Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />';

filesToUpdate.forEach(relPath => {
  const fullPath = path.join(__dirname, relPath);
  if (!fs.existsSync(fullPath)) return;

  let content = fs.readFileSync(fullPath, 'utf8');
  let changed = false;

  if (content.includes(oldSpanOpen1)) {
    content = content.replace(oldSpanOpen1, newSpanOpen1);
    changed = true;
  }
  if (content.includes(oldSpanOpen2)) {
    content = content.replace(oldSpanOpen2, newSpanOpen2);
    changed = true;
  }
  if (content.includes(oldSpanOpen3)) {
    content = content.replace(oldSpanOpen3, newSpanOpen3);
    changed = true;
  }
  
  // Replace the image
  if (changed && content.includes(oldImg)) {
    content = content.replace(oldImg, newImg);
  } else if (content.includes(oldImg)) {
     // fallback if span regex didn't match perfectly, still replace image
     content = content.replace(oldImg, newImg);
     changed = true;
  }

  // Handle case where we missed the precise span match but need to remove border class
  // just general regex to be safe
  const spanRegex = /<span className="w-8 h-8 rounded-full border border-dark-borderLight flex items-center justify-center text-sm cursor-pointer hover:bg-dark-borderLight transition-colors">/g;
  if (spanRegex.test(content)) {
    content = content.replace(spanRegex, newSpanOpen1);
    content = content.replace(oldImg, newImg);
    changed = true;
  }
  
  if (changed) {
    fs.writeFileSync(fullPath, content, 'utf8');
    console.log(`Fixed: ${relPath}`);
  }
});
