const https = require('https');

const urls = [
  "https://img.freepik.com/free-photo/young-man-fishing-lake_1150-13788.jpg",
  "https://img.freepik.com/free-photo/man-fishing-lake_1150-13788.jpg",
  "https://img.freepik.com/free-photo/man-fishing-lake-with-fishing-rod_1303-16279.jpg",
  "https://img.freepik.com/free-photo/silhouettes-fishermen-fog-lake_146671-19363.jpg",
  "https://img.freepik.com/free-photo/man-fishing-on-lake_23-2148154569.jpg"
];

urls.forEach(url => {
  https.get(url, (res) => {
    console.log(`${url} : ${res.statusCode}`);
  }).on('error', (e) => {
    console.error(e);
  });
});
