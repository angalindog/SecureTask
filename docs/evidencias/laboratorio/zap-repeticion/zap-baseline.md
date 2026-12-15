# ZAP Scanning Report

ZAP by [Checkmarx](https://checkmarx.com/).


## Summary of Alerts

| Risk Level | Number of Alerts |
| --- | --- |
| High | 0 |
| Medium | 0 |
| Low | 0 |
| Informational | 6 |




## Insights

| Level | Reason | Site | Description | Statistic |
| --- | --- | --- | --- | --- |
| Info | Informational | https://securetask:5000 | Percentage of responses with status code 2xx | 93 % |
| Info | Informational | https://securetask:5000 | Percentage of responses with status code 4xx | 6 % |
| Info | Informational | https://securetask:5000 | Percentage of endpoints with content type image/svg+xml | 8 % |
| Info | Informational | https://securetask:5000 | Percentage of endpoints with content type text/css | 8 % |
| Info | Informational | https://securetask:5000 | Percentage of endpoints with content type text/html | 75 % |
| Info | Informational | https://securetask:5000 | Percentage of endpoints with content type text/javascript | 8 % |
| Info | Informational | https://securetask:5000 | Percentage of endpoints with method GET | 66 % |
| Info | Informational | https://securetask:5000 | Percentage of endpoints with method POST | 33 % |
| Info | Informational | https://securetask:5000 | Count of total endpoints | 12    |







## Alerts

| Name | Risk Level | Number of Instances |
| --- | --- | --- |
| Authentication Request Identified | Informational | 2 |
| Information Disclosure - Information in Browser localStorage | Informational | 3 |
| Non-Storable Content | Informational | Systemic |
| Re-examine Cache-control Directives | Informational | 4 |
| Session Management Response Identified | Informational | 5 |
| User Controllable HTML Element Attribute (Potential XSS) | Informational | 8 |




## Alert Detail



### [ Authentication Request Identified ](https://www.zaproxy.org/docs/alerts/10111/)



##### Informational (Low)

### Description

The given request has been identified as an authentication request. The 'Other Info' field contains a set of key=value lines which identify any relevant fields. If the request is in a context which has an Authentication Method set to "Auto-Detect" then this rule will change the authentication to match the request identified.

* URL: https://securetask:5000/
  * Node Name: `https://securetask:5000/ ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=username
userValue=ZAP
passwordParam=password
referer=https://securetask:5000
csrfToken=csrf`
* URL: https://securetask:5000/registro
  * Node Name: `https://securetask:5000/registro ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=username
userValue=ZAP
passwordParam=password
referer=https://securetask:5000/registro
csrfToken=csrf`


Instances: 2

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/)



#### Source ID: 3

### [ Information Disclosure - Information in Browser localStorage ](https://www.zaproxy.org/docs/alerts/120000/)



##### Informational (High)

### Description

Information was stored in browser localStorage.
This is not unusual or necessarily unsafe - this informational alert has been raised to help you get a better understanding of what this app is doing. For more details see the Client tabs - this information was set directly in the browser and will therefore not necessarily appear in this form in any HTTP(S) messages.

* URL: https://securetask:5000/
  * Node Name: `https://securetask:5000/`
  * Method: `GET`
  * Parameter: `securetask-tema`
  * Attack: ``
  * Evidence: ``
  * Other Info: `The following data (key=value) was set: securetask-tema=dark
Note that this alert will only be raised once for each URL + key.`
* URL: https://securetask:5000/recuperar
  * Node Name: `https://securetask:5000/recuperar`
  * Method: `GET`
  * Parameter: `securetask-tema`
  * Attack: ``
  * Evidence: ``
  * Other Info: `The following data (key=value) was set: securetask-tema=dark
Note that this alert will only be raised once for each URL + key.`
* URL: https://securetask:5000/registro
  * Node Name: `https://securetask:5000/registro`
  * Method: `GET`
  * Parameter: `securetask-tema`
  * Attack: ``
  * Evidence: ``
  * Other Info: `The following data (key=value) was set: securetask-tema=light
Note that this alert will only be raised once for each URL + key.`


Instances: 3

### Solution

This is an informational alert and no action is necessary. 

### Reference



#### CWE Id: [ 359 ](https://cwe.mitre.org/data/definitions/359.html)


#### WASC Id: 13

#### Source ID: 3

### [ Non-Storable Content ](https://www.zaproxy.org/docs/alerts/10049/)



##### Informational (Medium)

### Description

The response contents are not storable by caching components such as proxy servers. If the response does not contain sensitive, personal or user-specific information, it may benefit from being stored and cached, to improve performance.

* URL: https://securetask:5000
  * Node Name: `https://securetask:5000`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: https://securetask:5000/robots.txt
  * Node Name: `https://securetask:5000/robots.txt`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: https://securetask:5000/static/favicon.svg
  * Node Name: `https://securetask:5000/static/favicon.svg`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: https://securetask:5000/static/style.css
  * Node Name: `https://securetask:5000/static/style.css`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: https://securetask:5000/
  * Node Name: `https://securetask:5000/ ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``

Instances: Systemic


### Solution

The content may be marked as storable by ensuring that the following conditions are satisfied:
The request method must be understood by the cache and defined as being cacheable ("GET", "HEAD", and "POST" are currently defined as cacheable)
The response status code must be understood by the cache (one of the 1XX, 2XX, 3XX, 4XX, or 5XX response classes are generally understood)
The "no-store" cache directive must not appear in the request or response header fields
For caching by "shared" caches such as "proxy" caches, the "private" response directive must not appear in the response
For caching by "shared" caches such as "proxy" caches, the "Authorization" header field must not appear in the request, unless the response explicitly allows it (using one of the "must-revalidate", "public", or "s-maxage" Cache-Control response directives)
In addition to the conditions above, at least one of the following conditions must also be satisfied by the response:
It must contain an "Expires" header field
It must contain a "max-age" response directive
For "shared" caches such as "proxy" caches, it must contain a "s-maxage" response directive
It must contain a "Cache Control Extension" that allows it to be cached
It must have a status code that is defined as cacheable by default (200, 203, 204, 206, 300, 301, 404, 405, 410, 414, 501).

### Reference


* [ https://datatracker.ietf.org/doc/html/rfc7234 ](https://datatracker.ietf.org/doc/html/rfc7234)
* [ https://datatracker.ietf.org/doc/html/rfc7231 ](https://datatracker.ietf.org/doc/html/rfc7231)
* [ https://www.w3.org/Protocols/rfc2616/rfc2616-sec13.html ](https://www.w3.org/Protocols/rfc2616/rfc2616-sec13.html)


#### CWE Id: [ 524 ](https://cwe.mitre.org/data/definitions/524.html)


#### WASC Id: 13

#### Source ID: 3

### [ Re-examine Cache-control Directives ](https://www.zaproxy.org/docs/alerts/10015/)



##### Informational (Low)

### Description

The cache-control header has not been set properly or is missing, allowing the browser and proxies to cache content. For static assets like css, js, or image files this might be intended, however, the resources should be reviewed to ensure that no sensitive content will be cached.

* URL: https://securetask:5000
  * Node Name: `https://securetask:5000`
  * Method: `GET`
  * Parameter: `cache-control`
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: https://securetask:5000/
  * Node Name: `https://securetask:5000/`
  * Method: `GET`
  * Parameter: `cache-control`
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: https://securetask:5000/recuperar
  * Node Name: `https://securetask:5000/recuperar`
  * Method: `GET`
  * Parameter: `cache-control`
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: https://securetask:5000/registro
  * Node Name: `https://securetask:5000/registro`
  * Method: `GET`
  * Parameter: `cache-control`
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``


Instances: 4

### Solution

For secure content, ensure the cache-control HTTP header is set with "no-cache, no-store, must-revalidate". If an asset should be cached consider setting the directives "public, max-age, immutable".

### Reference


* [ https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html#web-content-caching ](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html#web-content-caching)
* [ https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Cache-Control ](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Cache-Control)
* [ https://grayduck.mn/2021/09/13/cache-control-recommendations/ ](https://grayduck.mn/2021/09/13/cache-control-recommendations/)


#### CWE Id: [ 525 ](https://cwe.mitre.org/data/definitions/525.html)


#### WASC Id: 13

#### Source ID: 3

### [ Session Management Response Identified ](https://www.zaproxy.org/docs/alerts/10112/)



##### Informational (Medium)

### Description

The given response has been identified as containing a session management token. The 'Other Info' field contains a set of header tokens that can be used in the Header Based Session Management Method. If the request is in a context which has a Session Management Method set to "Auto-Detect" then this rule will change the session management to use the tokens identified.

* URL: https://securetask:5000
  * Node Name: `https://securetask:5000`
  * Method: `GET`
  * Parameter: `__Host-st_session`
  * Attack: ``
  * Evidence: `__Host-st_session`
  * Other Info: `cookie:__Host-st_session`
* URL: https://securetask:5000/
  * Node Name: `https://securetask:5000/ ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: `__Host-st_session`
  * Attack: ``
  * Evidence: `__Host-st_session`
  * Other Info: `cookie:__Host-st_session`
* URL: https://securetask:5000/recuperar
  * Node Name: `https://securetask:5000/recuperar ()(csrf,username)`
  * Method: `POST`
  * Parameter: `__Host-st_session`
  * Attack: ``
  * Evidence: `__Host-st_session`
  * Other Info: `cookie:__Host-st_session`
* URL: https://securetask:5000/registro
  * Node Name: `https://securetask:5000/registro ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: `__Host-st_session`
  * Attack: ``
  * Evidence: `__Host-st_session`
  * Other Info: `cookie:__Host-st_session`
* URL: https://securetask:5000/
  * Node Name: `https://securetask:5000/ ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: `__Host-st_session`
  * Attack: ``
  * Evidence: `__Host-st_session`
  * Other Info: `cookie:__Host-st_session`


Instances: 5

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/)



#### Source ID: 3

### [ User Controllable HTML Element Attribute (Potential XSS) ](https://www.zaproxy.org/docs/alerts/10031/)



##### Informational (Low)

### Description

This check looks at user-supplied input in query string parameters and POST data to identify where certain HTML attribute values might be controlled. This provides hot-spot detection for XSS (cross-site scripting) that will require further review by a security analyst to determine exploitability.

* URL: https://securetask:5000/
  * Node Name: `https://securetask:5000/ ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: `csrf`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

https://securetask:5000/

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
csrf=c1Iz2DcuLO5QvbO2HLeqo4CG8MMUo93_k5sQPRKjycI

The user-controlled value was:
c1iz2dculo5qvbo2hleqo4cg8mmuo93_k5sqprkjyci`
* URL: https://securetask:5000/
  * Node Name: `https://securetask:5000/ ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: `password`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

https://securetask:5000/

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
password=ZAP

The user-controlled value was:
zap`
* URL: https://securetask:5000/
  * Node Name: `https://securetask:5000/ ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: `username`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

https://securetask:5000/

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
username=ZAP

The user-controlled value was:
zap`
* URL: https://securetask:5000/recuperar
  * Node Name: `https://securetask:5000/recuperar ()(csrf,username)`
  * Method: `POST`
  * Parameter: `csrf`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

https://securetask:5000/recuperar

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
csrf=c1Iz2DcuLO5QvbO2HLeqo4CG8MMUo93_k5sQPRKjycI

The user-controlled value was:
c1iz2dculo5qvbo2hleqo4cg8mmuo93_k5sqprkjyci`
* URL: https://securetask:5000/recuperar
  * Node Name: `https://securetask:5000/recuperar ()(csrf,username)`
  * Method: `POST`
  * Parameter: `username`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

https://securetask:5000/recuperar

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
username=ZAP

The user-controlled value was:
zap`
* URL: https://securetask:5000/registro
  * Node Name: `https://securetask:5000/registro ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: `csrf`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

https://securetask:5000/registro

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
csrf=c1Iz2DcuLO5QvbO2HLeqo4CG8MMUo93_k5sQPRKjycI

The user-controlled value was:
c1iz2dculo5qvbo2hleqo4cg8mmuo93_k5sqprkjyci`
* URL: https://securetask:5000/registro
  * Node Name: `https://securetask:5000/registro ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: `password`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

https://securetask:5000/registro

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
password=ZAP

The user-controlled value was:
zap`
* URL: https://securetask:5000/registro
  * Node Name: `https://securetask:5000/registro ()(csrf,password,username)`
  * Method: `POST`
  * Parameter: `username`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

https://securetask:5000/registro

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
username=ZAP

The user-controlled value was:
zap`


Instances: 8

### Solution

Validate all input and sanitize output it before writing to any HTML attributes.

### Reference


* [ https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html ](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html)


#### CWE Id: [ 20 ](https://cwe.mitre.org/data/definitions/20.html)


#### WASC Id: 20

#### Source ID: 3


