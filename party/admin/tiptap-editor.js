import { Editor, Node, mergeAttributes } from '@tiptap/core';
import Image from '@tiptap/extension-image';
import { TableKit } from '@tiptap/extension-table';
import TextAlign from '@tiptap/extension-text-align';
import {
  BackgroundColor,
  Color,
  FontFamily,
  FontSize,
  TextStyle,
} from '@tiptap/extension-text-style';
import Youtube from '@tiptap/extension-youtube';
import StarterKit from '@tiptap/starter-kit';

const Video = Node.create({
  name: 'video',
  group: 'block',
  atom: true,

  addAttributes() {
    return {
      src: {
        default: null,
        parseHTML: (element) => element.getAttribute('src')
          || element.querySelector('source')?.getAttribute('src'),
      },
      controls: { default: true },
      poster: { default: null },
    };
  },

  parseHTML() {
    return [{ tag: 'video' }];
  },

  renderHTML({ HTMLAttributes }) {
    const { src, ...attributes } = HTMLAttributes;
    return ['video', mergeAttributes(attributes, { controls: true }), ['source', { src }]];
  },
});

const extensions = [
  StarterKit,
  Color,
  FontFamily,
  Image.configure({ inline: false, allowBase64: false }),
  TableKit,
  TextAlign.configure({ types: ['heading', 'paragraph'] }),
  TextStyle,
  BackgroundColor,
  FontSize,
  Video,
  Youtube,
];

const toolbarItems = [
  { label: 'Bold', active: 'bold', run: (editor) => editor.chain().focus().toggleBold().run() },
  { label: 'Italic', active: 'italic', run: (editor) => editor.chain().focus().toggleItalic().run() },
  { label: 'Underline', active: 'underline', run: (editor) => editor.chain().focus().toggleUnderline().run() },
  { label: 'Strikethrough', active: 'strike', run: (editor) => editor.chain().focus().toggleStrike().run() },
  { label: 'Heading', active: 'heading', run: (editor) => editor.chain().focus().toggleHeading({ level: 2 }).run() },
  { label: 'Bulleted list', active: 'bulletList', run: (editor) => editor.chain().focus().toggleBulletList().run() },
  { label: 'Numbered list', active: 'orderedList', run: (editor) => editor.chain().focus().toggleOrderedList().run() },
  { label: 'Quote', active: 'blockquote', run: (editor) => editor.chain().focus().toggleBlockquote().run() },
  { label: 'Align left', run: (editor) => editor.chain().focus().setTextAlign('left').run() },
  { label: 'Center', run: (editor) => editor.chain().focus().setTextAlign('center').run() },
  { label: 'Align right', run: (editor) => editor.chain().focus().setTextAlign('right').run() },
  { label: 'Font family', run: (editor) => setTextStyle(editor, 'font family') },
  { label: 'Font size', run: (editor) => setTextStyle(editor, 'font size') },
  { label: 'Text color', run: (editor) => setTextStyle(editor, 'text color') },
  { label: 'Text highlight', run: (editor) => setTextStyle(editor, 'background color') },
  { label: 'Horizontal rule', run: (editor) => editor.chain().focus().setHorizontalRule().run() },
  { label: 'Insert link', run: (editor) => setLink(editor) },
  { label: 'Insert image', run: (editor) => insertMedia(editor, 'image') },
  { label: 'Insert video', run: (editor) => insertMedia(editor, 'video') },
  { label: 'Insert YouTube video', run: (editor) => insertMedia(editor, 'youtube') },
  { label: 'Insert table', run: (editor) => editor.chain().focus().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run() },
  { label: 'Undo', run: (editor) => editor.chain().focus().undo().run() },
  { label: 'Redo', run: (editor) => editor.chain().focus().redo().run() },
  { label: 'Clear formatting', run: (editor) => editor.chain().focus().unsetAllMarks().clearNodes().run() },
];

function validMediaUrl(value) {
  try {
    const url = new URL(value);
    return ['http:', 'https:'].includes(url.protocol) ? url.href : null;
  } catch {
    return null;
  }
}

function setTextStyle(editor, style) {
  const promptText = {
    'font family': 'Enter a font family name',
    'font size': 'Enter a font size, such as 18px',
    'text color': 'Enter a text color, such as #164e36',
    'background color': 'Enter a background color, such as #fff2cc',
  }[style];
  const value = window.prompt(promptText);
  if (!value) return;

  const chain = editor.chain().focus();
  if (style === 'font family') chain.setFontFamily(value.trim());
  if (style === 'font size') chain.setFontSize(value.trim());
  if (style === 'text color') chain.setColor(value.trim());
  if (style === 'background color') chain.setBackgroundColor(value.trim());
  chain.run();
}

function insertMedia(editor, type) {
  const url = window.prompt(`Enter the ${type} URL`);
  if (!url) return;

  const src = validMediaUrl(url.trim());
  if (!src) {
    window.alert('Enter a valid http or https URL.');
    return;
  }

  if (type === 'image') editor.chain().focus().setImage({ src }).run();
  if (type === 'video') editor.chain().focus().insertContent({ type: 'video', attrs: { src } }).run();
  if (type === 'youtube') editor.chain().focus().setYoutubeVideo({ src }).run();
}

function setLink(editor) {
  const current = editor.getAttributes('link').href || '';
  const value = window.prompt('Enter a link URL (leave blank to remove the link)', current);
  if (value === null) return;
  if (!value.trim()) {
    editor.chain().focus().unsetLink().run();
    return;
  }

  const href = value.trim();
  if (!/^(https?:\/\/|mailto:)/i.test(href)) {
    window.alert('Enter a valid http, https, or mailto URL.');
    return;
  }
  editor.chain().focus().setLink({ href }).run();
}

function createButton(item, editor) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = item.label;
  button.title = item.label;
  button.setAttribute('aria-label', item.label);
  button.addEventListener('mousedown', (event) => event.preventDefault());
  button.addEventListener('click', () => item.run(editor));
  return button;
}

function mountEditor(source) {
  const wrapper = document.createElement('div');
  wrapper.className = 'tiptap-admin-editor';
  const toolbar = document.createElement('div');
  toolbar.className = 'tiptap-admin-toolbar';
  toolbar.setAttribute('role', 'toolbar');
  toolbar.setAttribute('aria-label', 'Rich text formatting');

  const surface = document.createElement('div');
  surface.className = 'tiptap-admin-surface';
  const sourceButton = document.createElement('button');
  sourceButton.type = 'button';
  sourceButton.textContent = 'HTML source';
  sourceButton.addEventListener('click', () => {
    const showingSource = !source.classList.contains('tiptap-admin-source-mode');
    if (showingSource) {
      source.value = editor.getHTML();
      source.classList.remove('tiptap-source-hidden');
      source.classList.add('tiptap-admin-source-mode');
      surface.classList.add('tiptap-source-hidden');
    } else {
      editor.commands.setContent(source.value);
      source.classList.remove('tiptap-admin-source-mode');
      source.classList.add('tiptap-source-hidden');
      surface.classList.remove('tiptap-source-hidden');
    }
  });

  const label = document.querySelector(`label[for="${CSS.escape(source.id)}"]`);
  const accessibleName = label?.textContent?.trim() || 'Rich text content';
  surface.setAttribute('aria-label', accessibleName);
  const editor = new Editor({
    element: surface,
    extensions,
    content: source.value,
    onUpdate: ({ editor: currentEditor }) => {
      source.value = currentEditor.getHTML();
    },
    onSelectionUpdate: ({ editor: currentEditor }) => {
      toolbar.querySelectorAll('[data-active-mark]').forEach((button) => {
        button.classList.toggle('is-active', currentEditor.isActive(button.dataset.activeMark));
      });
    },
  });

  toolbarItems.forEach((item) => {
    const button = createButton(item, editor);
    if (item.active) button.dataset.activeMark = item.active;
    toolbar.appendChild(button);
  });
  toolbar.appendChild(sourceButton);
  wrapper.append(toolbar, surface);
  source.before(wrapper);
  source.classList.add('tiptap-source-hidden');
  source.closest('form')?.addEventListener('submit', () => {
    if (!source.classList.contains('tiptap-admin-source-mode')) {
      source.value = editor.getHTML();
    }
  });
}

function initializeEditors() {
  document.querySelectorAll('textarea[data-tiptap-editor]').forEach((source) => {
    try {
      mountEditor(source);
    } catch (error) {
      console.error('Unable to initialize the Tiptap editor.', error);
      const notice = document.createElement('p');
      notice.className = 'tiptap-admin-error';
      notice.textContent = 'The rich-text editor could not be loaded. You can still edit the HTML in the text area below.';
      source.before(notice);
    }
  });
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initializeEditors);
} else {
  initializeEditors();
}
