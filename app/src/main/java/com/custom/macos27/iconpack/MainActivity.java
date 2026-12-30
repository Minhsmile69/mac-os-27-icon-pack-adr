package com.custom.macos27.iconpack;

import android.app.Activity;
import android.content.Intent;
import android.content.res.XmlResourceParser;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextWatcher;
import android.util.LruCache;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.BaseAdapter;
import android.widget.EditText;
import android.widget.GridView;
import android.widget.ImageView;
import android.widget.TextView;
import android.widget.Toast;

import org.xmlpull.v1.XmlPullParser;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

public class MainActivity extends Activity {

    private final List<IconEntry> allIcons = new ArrayList<>();
    private final List<IconEntry> filteredIcons = new ArrayList<>();
    private LruCache<String, Bitmap> thumbCache;
    private IconAdapter adapter;
    private boolean isPickerMode = false;

    private static class IconEntry {
        final String drawableName;
        final String displayName;
        final int resId;

        IconEntry(String drawableName, int resId) {
            this.drawableName = drawableName;
            this.displayName = formatLabel(drawableName);
            this.resId = resId;
        }

        private static String formatLabel(String raw) {
            String[] parts = raw.split("_");
            StringBuilder sb = new StringBuilder();
            for (String p : parts) {
                if (p.isEmpty()) continue;
                if (sb.length() > 0) sb.append(' ');
                if (p.length() == 1) {
                    sb.append(p.toUpperCase(Locale.ROOT));
                } else {
                    sb.append(Character.toUpperCase(p.charAt(0))).append(p.substring(1));
                }
            }
            return sb.length() > 0 ? sb.toString() : raw;
        }
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        Intent intent = getIntent();
        String action = intent != null ? intent.getAction() : null;
        if (Intent.ACTION_PICK.equals(action)
                || Intent.ACTION_GET_CONTENT.equals(action)
                || "org.adw.launcher.icons.ACTION_PICK_ICON".equals(action)
                || "com.oneplus.launcher.icons.ACTION_PICK_ICON".equals(action)
                || "com.novalauncher.THEME".equals(action)) {
            isPickerMode = true;
        }

        int maxMemKb = (int) (Runtime.getRuntime().maxMemory() / 1024L);
        int cacheSizeKb = Math.max(4096, maxMemKb / 8);
        thumbCache = new LruCache<String, Bitmap>(cacheSizeKb) {
            @Override
            protected int sizeOf(String key, Bitmap value) {
                return Math.max(1, value.getByteCount() / 1024);
            }
        };

        loadIconsFromXml();
        filteredIcons.addAll(allIcons);

        TextView subtitle = findViewById(R.id.subtitle_text);
        subtitle.setText(allIcons.size() + " icon từ nguồn zagnut531/macOS-27-Icons");

        GridView grid = findViewById(R.id.icon_grid);
        adapter = new IconAdapter();
        grid.setAdapter(adapter);

        grid.setOnItemClickListener((parent, view, position, id) -> {
            IconEntry entry = filteredIcons.get(position);
            if (isPickerMode) {
                returnPickedIcon(entry);
            } else {
                Toast.makeText(
                        this,
                        entry.displayName + " (" + entry.drawableName + ")",
                        Toast.LENGTH_SHORT
                ).show();
            }
        });

        EditText search = findViewById(R.id.search_input);
        search.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {}

            @Override
            public void onTextChanged(CharSequence s, int start, int before, int count) {
                filter(s == null ? "" : s.toString());
            }

            @Override
            public void afterTextChanged(Editable s) {}
        });
    }

    private void loadIconsFromXml() {
        XmlResourceParser parser = null;
        try {
            parser = getResources().getXml(R.xml.drawable);
            int eventType = parser.getEventType();
            String pkg = getPackageName();
            while (eventType != XmlPullParser.END_DOCUMENT) {
                if (eventType == XmlPullParser.START_TAG && "item".equals(parser.getName())) {
                    String name = parser.getAttributeValue(null, "drawable");
                    if (name != null && !name.isEmpty()) {
                        int resId = getResources().getIdentifier(name, "drawable", pkg);
                        if (resId != 0) {
                            allIcons.add(new IconEntry(name, resId));
                        }
                    }
                }
                eventType = parser.next();
            }
        } catch (Exception ignored) {
        } finally {
            if (parser != null) {
                parser.close();
            }
        }
    }

    private void filter(String query) {
        String q = query.trim().toLowerCase(Locale.ROOT);
        filteredIcons.clear();
        if (q.isEmpty()) {
            filteredIcons.addAll(allIcons);
        } else {
            for (IconEntry entry : allIcons) {
                if (entry.drawableName.contains(q)
                        || entry.displayName.toLowerCase(Locale.ROOT).contains(q)) {
                    filteredIcons.add(entry);
                }
            }
        }
        adapter.notifyDataSetChanged();
    }

    private void returnPickedIcon(IconEntry entry) {
        Intent result = new Intent();
        try {
            BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inScaled = false;
            Bitmap bmp = BitmapFactory.decodeResource(getResources(), entry.resId, opts);
            if (bmp != null) {
                int maxPick = 256;
                if (bmp.getWidth() > maxPick || bmp.getHeight() > maxPick) {
                    bmp = Bitmap.createScaledBitmap(bmp, maxPick, maxPick, true);
                }
                result.putExtra("icon", bmp);
                result.putExtra(Intent.EXTRA_SHORTCUT_ICON, bmp);
            }
        } catch (Throwable ignored) {
        }
        Intent.ShortcutIconResource iconRes =
                Intent.ShortcutIconResource.fromContext(this, entry.resId);
        result.putExtra(Intent.EXTRA_SHORTCUT_ICON_RESOURCE, iconRes);
        setResult(RESULT_OK, result);
        finish();
    }

    private Bitmap getThumbnail(IconEntry entry) {
        Bitmap cached = thumbCache.get(entry.drawableName);
        if (cached != null) return cached;

        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        BitmapFactory.decodeResource(getResources(), entry.resId, bounds);

        int sample = 1;
        int target = 128;
        while ((bounds.outWidth / sample) > target * 2 || (bounds.outHeight / sample) > target * 2) {
            sample *= 2;
        }
        BitmapFactory.Options opts = new BitmapFactory.Options();
        opts.inSampleSize = sample;
        Bitmap bmp = BitmapFactory.decodeResource(getResources(), entry.resId, opts);
        if (bmp != null) {
            thumbCache.put(entry.drawableName, bmp);
        }
        return bmp;
    }

    private class IconAdapter extends BaseAdapter {
        private final LayoutInflater inflater = LayoutInflater.from(MainActivity.this);

        @Override
        public int getCount() {
            return filteredIcons.size();
        }

        @Override
        public Object getItem(int position) {
            return filteredIcons.get(position);
        }

        @Override
        public long getItemId(int position) {
            return position;
        }

        @Override
        public View getView(int position, View convertView, ViewGroup parent) {
            ViewHolder vh;
            if (convertView == null) {
                convertView = inflater.inflate(R.layout.item_icon, parent, false);
                vh = new ViewHolder();
                vh.image = convertView.findViewById(R.id.icon_image);
                vh.label = convertView.findViewById(R.id.icon_label);
                convertView.setTag(vh);
            } else {
                vh = (ViewHolder) convertView.getTag();
            }
            IconEntry entry = filteredIcons.get(position);
            vh.label.setText(entry.displayName);
            vh.image.setImageBitmap(getThumbnail(entry));
            return convertView;
        }

        private class ViewHolder {
            ImageView image;
            TextView label;
        }
    }
}
